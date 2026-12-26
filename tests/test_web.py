import json
import os
import platform
import re
import runpy
import shutil
import struct
import subprocess
import tarfile
import unittest
import zipfile
from types import SimpleNamespace
from unittest import mock

from support import ROOT, GameTestCase, keydown

import pygame

WEB = ROOT / "web"
SITE = ROOT / "build/web/slingshot/build/web"

# Runs fullscreen.js in a stand-in for a browser and prints the calls that a tap causes.
HARNESS = """
const setup = %s;
const calls = [];
let tap;
console.warn = () => {};
globalThis.document = {
    fullscreenElement: setup.active ? {} : null,
    documentElement: setup.supported
        ? {requestFullscreen: async () => { calls.push("fullscreen"); if (setup.refused) throw new Error("refused"); }} : {},
    addEventListener: (type, listener) => { if (type === "pointerup") tap = listener; },
};
globalThis.matchMedia = () => ({matches: setup.installed});
globalThis.screen = {orientation: {lock: async (o) => { calls.push(o); throw new Error("unsupported"); }}};
require(%s);
Promise.resolve(tap({pointerType: setup.pointer})).then(() => console.log(JSON.stringify(calls)));
"""


class WebTest(unittest.TestCase):
    def test_manifest_describes_an_installable_app(self):
        manifest = json.loads((WEB / "manifest.json").read_text())
        self.assertEqual(manifest["display"], "fullscreen")
        self.assertEqual(manifest["orientation"], "landscape")
        self.assertTrue(manifest["name"] and manifest["start_url"])
        self.assertLessEqual({"192x192", "512x512"}, {icon["sizes"] for icon in manifest["icons"]})
        for icon in manifest["icons"]:
            with self.subTest(icon=icon["src"]):
                header = (WEB / icon["src"]).read_bytes()[:24]
                self.assertEqual("%dx%d" % struct.unpack(">II", header[16:24]), icon["sizes"])

    def test_page_only_uses_files_that_exist(self):
        files = re.findall(r'(?:href|src)="([^"]+)"', (WEB / "head.html").read_text())
        self.assertIn("manifest.json", files)
        for name in files:
            self.assertTrue((WEB / name).is_file(), name)

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_tap_enters_fullscreen(self):
        usual = {"supported": True, "active": False, "installed": False, "refused": False, "pointer": "touch"}
        for change, expected in (
            ({}, ["fullscreen", "landscape"]),
            ({"active": True}, []),
            ({"installed": True}, []),
            ({"pointer": "mouse"}, []),
            ({"supported": False}, []),
            ({"refused": True}, ["fullscreen"]),
        ):
            with self.subTest(**change):
                script = HARNESS % (json.dumps({**usual, **change}), json.dumps(str(WEB / "fullscreen.js")))
                result = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=20)
                self.assertEqual(result.stderr, "")
                self.assertEqual(json.loads(result.stdout), expected)


class LocalStorage:
    def __init__(self):
        self.items = {}

    def getItem(self, key):
        return self.items.get(key)

    def setItem(self, key, value):
        self.items[key] = value


class BlockedStorage:
    def getItem(self, key):
        raise RuntimeError("SecurityError")

    def setItem(self, key, value):
        raise RuntimeError("SecurityError")


class WebGameTest(GameTestCase):
    def setUp(self):
        super().setUp()
        self.storage = LocalStorage()

    def open_page(self, coarse, search=""):
        """Run web/main.py up to its main loop, in a browser whose main pointer is a finger or a mouse."""
        window = SimpleNamespace(
            screen=SimpleNamespace(width=1920, height=1080),
            location=SimpleNamespace(search=search),
            localStorage=self.storage,
            matchMedia=lambda query: SimpleNamespace(matches={"(pointer: coarse)": coarse}[query]))
        patch = mock.patch.object(platform, "window", window, create=True)
        patch.start()
        self.addCleanup(patch.stop)
        with mock.patch("asyncio.run", side_effect=lambda loop: loop.close()):
            self.game = runpy.run_path(str(WEB / "main.py"))["WebGame"]()

    def test_buttons_are_shown_only_when_the_main_pointer_is_a_finger(self):
        for coarse in (True, False):
            with self.subTest(coarse=coarse):
                self.open_page(coarse)
                self.start()
                with mock.patch.object(self.game.controls, "draw") as draw:
                    self.game.draw()
                self.assertEqual(draw.called, coarse)

    def test_desktops_get_more_pixels_than_phones(self):
        for coarse, size in ((True, (960, 540)), (False, (1280, 720))):
            with self.subTest(coarse=coarse):
                self.open_page(coarse)
                self.assertEqual(self.game.view.screen.get_size(), size)

    def test_frame_rate_is_shown_on_request(self):
        for search, shown in (("", False), ("?fps", True)):
            with self.subTest(search=search):
                self.open_page(False, search)
                self.start()
                self.game.view.stats.text = "30 fps"
                font = mock.Mock(wraps=self.Settings.font)
                with mock.patch.object(self.Settings, "font", font):
                    self.game.draw()
                self.assertEqual("30 fps" in [c.args[0] for c in font.render.call_args_list], shown)

    def play(self, *durations):
        """Run the main loop with frames of the given seconds. Return the number of updates in each, and of draws."""
        clock, frames, updates = 0, iter(durations), []

        class Stop(Exception):
            pass

        async def next_frame(_):
            nonlocal clock
            try:
                clock += next(frames)
            except StopIteration:
                raise Stop
            updates.append(0)

        def update():
            updates[-1] += 1

        with mock.patch("asyncio.sleep", next_frame), mock.patch("time.perf_counter", lambda: clock), \
                mock.patch.object(self.game, "update", update), mock.patch.object(self.game, "draw") as draw:
            with self.assertRaises(Stop):
                self.game.run().send(None)
        return updates, draw.call_count

    def test_speed_does_not_depend_on_the_browser(self):
        self.open_page(False)
        for rate in (30, 60, 144):
            with self.subTest(rate=rate):
                updates, draws = self.play(*[1 / rate] * (rate * 10))
                self.assertAlmostEqual(sum(updates), 10 * self.Settings.FPS, delta=1)
                self.assertAlmostEqual(draws, sum(updates), delta=5)

    def test_slow_frames_are_caught_up_on_within_limits(self):
        self.open_page(False)
        tick = 1.01 / self.Settings.FPS
        updates, draws = self.play(0, 3 * tick, tick, 100 * tick, tick)
        self.assertEqual(updates, [1, 3, 1, 4, 1])
        self.assertEqual(draws, 5)

    def test_loop_handles_events(self):
        self.open_page(False)
        pygame.event.clear()
        pygame.event.post(keydown(pygame.K_RETURN))
        self.assertIsNotNone(self.game.menus.current)
        self.play(0)
        self.assertIsNone(self.game.menus.current)

    def test_input_does_not_wait_for_the_next_update(self):
        self.open_page(False)
        with mock.patch("pygame.event.get", side_effect=[[], [keydown(pygame.K_RETURN)]]):
            updates, draws = self.play(0, 0.1 / self.Settings.FPS)
        self.assertEqual((updates, draws), ([1, 0], 1))
        self.assertIsNone(self.game.menus.current)

    def test_sound_of_a_tap_does_not_wait_for_drawing(self):
        """The browser gets a turn between the tap and the drawing."""
        self.open_page(True)
        for event, expected in ((pygame.FINGERDOWN, [0, 1]), (pygame.FINGERMOTION, [1, 0])):
            tap = pygame.event.Event(event, finger_id=1, x=0, y=0)
            with self.subTest(pygame.event.event_name(event)), \
                    mock.patch("pygame.event.get", side_effect=[[tap], []]):
                self.assertEqual(self.play(0, 0), (expected, 1))

    def test_help_matches_the_controls(self):
        for coarse in (True, False):
            with self.subTest(coarse=coarse):
                self.open_page(coarse)
                self.assertEqual("Tap" in str(self.game.menus.help.body), coarse)
                self.assertEqual("Esc" in str(self.game.menus.help.body), not coarse)

    def test_menus_leave_out_what_a_page_cannot_do(self):
        for coarse in (True, False):
            with self.subTest(coarse=coarse):
                self.open_page(coarse)
                labels = {row.label for menu in (self.game.menus.title, self.game.menus.pause, self.game.menus.settings)
                          for row in menu.rows}
                self.assertTrue(labels.isdisjoint({"Quit", "Fullscreen"}))

    def change_rounds(self):
        menu = self.game.menus.current = self.game.menus.settings
        menu.focus = [row.label for row in menu.rows].index("Rounds")
        self.game.events.handle(keydown(pygame.K_RIGHT))

    def test_settings_survive_a_reload(self):
        self.open_page(False)
        self.assertEqual(self.game.preferences.ai_player, 2)
        self.change_rounds()
        # Other games on the same site share the storage.
        self.assertEqual(list(self.storage.items), ["slingshot.settings"])
        self.open_page(False)
        self.assertEqual((self.game.preferences.max_rounds, self.game.preferences.ai_player), (1, 2))

    def test_game_works_when_the_browser_blocks_storage(self):
        self.storage = BlockedStorage()
        self.open_page(False)
        self.change_rounds()
        self.assertEqual(self.game.preferences.max_rounds, 1)


@unittest.skipUnless(os.environ.get("CI"), "a local build may be missing or old")
class BuiltSiteTest(unittest.TestCase):
    """The site made by web/build.sh contains the sources."""

    def test_archives_contain_the_sources(self):
        expected = {"assets/main.py": WEB / "main.py"}
        for path in (ROOT / "src/slingshot").rglob("*"):
            if path.is_file() and "__pycache__" not in path.parts:
                expected["assets/" + path.relative_to(ROOT / "src").as_posix()] = path
        with tarfile.open(SITE / "slingshot.tar.gz") as tar, zipfile.ZipFile(SITE / "slingshot.apk") as apk:
            for name, path in expected.items():
                with self.subTest(name=name):
                    self.assertEqual(tar.extractfile(name).read(), path.read_bytes())
                    self.assertEqual(apk.read(name), path.read_bytes())

    def test_page_files_are_copies(self):
        self.assertIn((WEB / "head.html").read_text().strip(), (SITE / "index.html").read_text())
        for path in [WEB / "manifest.json", WEB / "fullscreen.js", *WEB.glob("icon-*.png")]:
            with self.subTest(name=path.name):
                self.assertEqual((SITE / path.name).read_bytes(), path.read_bytes())


if __name__ == "__main__":
    unittest.main()
