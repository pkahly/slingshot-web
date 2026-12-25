"""Shared fixtures. Import before pygame or slingshot."""
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
_home = tempfile.TemporaryDirectory()
os.environ["HOME"] = _home.name
SETTINGS_DIR = Path(_home.name, ".slingshot")

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "src" / "bin" / "slingshot"
sys.path.insert(0, str(ROOT / "src"))
sys.dont_write_bytecode = True

import pygame


def load_script():
    loader = importlib.machinery.SourceFileLoader("slingshot_main", str(SCRIPT))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def keydown(key, mod=0):
    return pygame.event.Event(pygame.KEYDOWN, key=key, mod=mod)


class GameTestCase(unittest.TestCase):
    # At this size one unit of the playfield is one pixel.
    DESKTOP = (800, 600)

    @classmethod
    def setUpClass(cls):
        cls.main = load_script()

    def setUp(self):
        from slingshot.settings import Settings
        self.Settings = Settings
        saved = {k: v for k, v in vars(Settings).items() if k.isupper()}
        self.addCleanup(lambda: [setattr(Settings, k, v) for k, v in saved.items()])
        SETTINGS_DIR.mkdir(exist_ok=True)
        (SETTINGS_DIR / "settings").unlink(missing_ok=True)
        self.game = self.new_game(self.DESKTOP)

    def new_game(self, desktop):
        with mock.patch("pygame.display.get_desktop_sizes", return_value=[desktop]):
            return self.main.Game()

    def start(self):
        self.game.menu = None
        self.step()

    def step(self, n=1):
        for _ in range(n):
            self.game.update()
            self.game.draw()

    def to_window(self, units):
        """Return where a position in playfield units is in the window."""
        frame = self.game.screen.get_rect()
        shown = frame.fit(pygame.display.get_surface().get_rect())
        return [round(o + u * self.Settings.SCALE * shown.w / frame.w) for o, u in zip(shown.topleft, units)]

    def choose(self, menu, item):
        """Activate a named row of a menu."""
        self.game.menu = menu
        menu.focus = [row.label for row in menu.rows].index(item)
        menu.activate()
        self.step()

    def place(self, body, pos, mass=64, radius=50):
        body.pos, body.mass, body.r = pos, mass, radius
        return body

    def planet(self, pos=(400, 300), mass=64, radius=50):
        from slingshot.planet import Planet
        return self.place(Planet([]), pos, mass, radius)

    def blackhole(self, pos):
        from slingshot.planet import Blackhole
        return self.place(Blackhole([]), pos, 650, 1)

    def set_planets(self, *planets):
        self.game.planetsprites = pygame.sprite.RenderPlain(planets)

    def place_ship(self, n, y=300):
        ship = self.game.players[n]
        ship.init()
        ship.rect.centery = y
        return ship

    def fire_at_opponent(self):
        """Player 1 fires straight at player 2 through empty space."""
        self.start()
        self.set_planets()
        self.place_ship(1, 300)
        self.place_ship(2, 300)
        self.game.player = 1
        self.game.fire()
        for _ in range(200):
            self.step()
            if self.game.round_over:
                return
        self.fail("missile never hit")

    def press(self, *events, release=True):
        """Feed events through the main loop, then quit it. Pressed keys are released by default."""
        queue = []
        for event in events:
            queue.append(event)
            if release and event.type == pygame.KEYDOWN:
                queue.append(pygame.event.Event(pygame.KEYUP, key=event.key))
        quit_event = pygame.event.Event(pygame.QUIT)
        with mock.patch("pygame.event.get", side_effect=[queue, [quit_event]]):
            self.game.run()
        self.game.q = False
