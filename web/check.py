"""Play the built site in Chromium, as a desktop and as a phone. Fails unless the game starts and reacts."""
import functools
import io
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pygame
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from slingshot.menu import ACCENT
from slingshot.settings import Settings

SITE = ROOT / "build/web/slingshot/build/web"
LOAD_TIME, REACTION_TIME = 60, 10 # seconds

# Measures what the page sends to the speakers.
LISTEN = """
const connect = AudioNode.prototype.connect;
const listeners = [];
AudioNode.prototype.connect = function (target, ...rest) {
    if (target instanceof AudioDestinationNode) {
        const analyser = this.context.createAnalyser();
        connect.call(this, analyser);
        listeners.push(analyser);
    }
    return connect.call(this, target, ...rest);
};
window.isLoud = () => listeners.some((analyser) => {
    const samples = new Float32Array(analyser.fftSize);
    analyser.getFloatTimeDomainData(samples);
    return samples.some((sample) => Math.abs(sample) > 0.05);
});
"""

# Like a browser that is set to block cookies
BLOCK_STORAGE = """
Object.defineProperty(window, "localStorage", {get() { throw new DOMException("denied", "SecurityError"); }});
"""

DESKTOP = {"viewport": {"width": 1280, "height": 720}}
PHONE = {"viewport": {"width": 844, "height": 390}, "screen": {"width": 844, "height": 390},
         "is_mobile": True, "has_touch": True}


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def picture(page):
    return pygame.image.load(io.BytesIO(page.screenshot()), "page.png")


def menu_is_open(image):
    """Look for the highlighted button that every menu has."""
    return pygame.mask.from_threshold(image, ACCENT, (12, 12, 12)).count() > 2000


def game_is_shown(image):
    """Look for the stars and planets, which a blank page or a loading screen do not have."""
    small = pygame.transform.scale(image, (80, 45))
    return len({tuple(small.get_at((x, y))) for x in range(80) for y in range(45)}) > 100


def wait_for(page, menu, seconds, step):
    end = time.monotonic() + seconds
    while True:
        image = picture(page)
        if game_is_shown(image) and menu_is_open(image) == menu:
            print("  ok:", step)
            return
        if time.monotonic() > end:
            path = ROOT / "build/check-failed.png"
            pygame.image.save(image, path)
            sys.exit("  FAILED: %s, see %s" % (step, path))
        page.wait_for_timeout(250)


def play(page, url, start, fire, pause):
    page.add_init_script(LISTEN)
    page.on("pageerror", lambda error: print("  page error:", error))
    page.goto(url)
    wait_for(page, True, LOAD_TIME, "title menu appears")
    start()
    wait_for(page, False, REACTION_TIME, "game starts")
    # Does nothing when the AI begins, which fires by itself.
    fire()
    page.wait_for_function("isLoud()", timeout=REACTION_TIME * 1000)
    print("  ok: shot is heard")
    pause()
    wait_for(page, True, REACTION_TIME, "game pauses")


def check_settings(page, url):
    """Lower the AI level once per page load. The second time only works if the first was remembered."""
    page.goto(url)
    for level in (1, 0):
        wait_for(page, True, LOAD_TIME, "title menu appears")
        for key in ("ArrowDown", "Enter", "ArrowLeft"):
            page.keyboard.press(key, delay=100)
        page.wait_for_function("level => (localStorage.getItem('slingshot.settings') || '').includes(level)",
                               arg="AI_Player: %d\n" % level, timeout=REACTION_TIME * 1000)
        print("  ok: AI level %d is saved" % level)
        page.reload()


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=SITE))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    # On localhost, pygbag looks for its packages on a development server.
    url = "http://127.0.0.1:%d/" % server.server_port

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()

        print("Desktop, with keys")
        page = browser.new_page(**DESKTOP)
        play(page, url, lambda: page.keyboard.press("Enter"), lambda: page.keyboard.press("Space"),
             lambda: page.keyboard.press("Escape"))
        page.close()

        print("Settings")
        page = browser.new_context(**DESKTOP).new_page()
        check_settings(page, url)
        page.close()

        print("Blocked storage")
        page = browser.new_page(**DESKTOP)
        page.add_init_script(BLOCK_STORAGE)
        page.goto(url)
        wait_for(page, True, LOAD_TIME, "title menu appears")
        page.keyboard.press("Enter")
        wait_for(page, False, REACTION_TIME, "game starts")
        page.close()

        print("Phone, with touches")
        page = browser.new_page(**PHONE)
        width, height = PHONE["viewport"].values()
        unit = height / Settings.HEIGHT
        # The Play button in the title menu, the fire button and the pause button, see touch.py
        play(page, url, lambda: page.touchscreen.tap(width / 2, height * 0.51),
             lambda: page.touchscreen.tap(width - 65 * unit, height - 45 * unit),
             lambda: page.touchscreen.tap(width - 195 * unit, 35 * unit))
        browser.close()


if __name__ == "__main__":
    main()
