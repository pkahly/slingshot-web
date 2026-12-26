"""The game in a browser. Built by web/build.sh."""
import asyncio
import platform
import time

import pygame

from slingshot.display import FrameStats, landscape_frame, write
from slingshot.game import Game
from slingshot.preferences import Preferences
from slingshot.settings import Settings
from slingshot.view import View

Settings.WEB = True
# Whether the main pointer is a finger rather than a mouse
Settings.TOUCH = bool(platform.window.matchMedia("(pointer: coarse)").matches)
Settings.AI_PLAYER = 2

# Drawing takes most of the time, so there are fewer pixels than the screen has.
screen = platform.window.screen
SIZE = landscape_frame((screen.width, screen.height), 960 * 540 if Settings.TOUCH else 1280 * 720)
SHOW_STATS = "fps" in platform.window.location.search
MAX_CATCH_UP = 4 # updates per drawn frame
PRESSES = (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN, pygame.FINGERDOWN)


class WebView(View):
    def __init__(self, fullscreen):
        self.stats = FrameStats()
        super().__init__(fullscreen)

    def desktop_size(self):
        return SIZE

    def set_fullscreen(self, fullscreen):
        pygame.display.set_mode(SIZE)

    def draw_status(self, game):
        super().draw_status(game)
        if SHOW_STATS:
            write(self.screen, self.stats.text, Settings.font, (255, 255, 0), midtop=(Settings.WIDTH / 2, 30))


class WebPreferences(Preferences):
    """Kept by the browser, as files are lost when the page closes. Browsers can refuse to store anything."""
    KEY = "slingshot.settings"

    def read(self):
        try:
            return platform.window.localStorage.getItem(self.KEY) or ""
        except Exception as error:
            print("settings not loaded:", error)
            return ""

    def write(self, text):
        try:
            platform.window.localStorage.setItem(self.KEY, text)
        except Exception as error:
            print("settings not saved:", error)


class WebGame(Game):
    VIEW = WebView
    PREFERENCES = WebPreferences

    async def run(self):
        """Draw as often as the browser allows, at most once per update, and keep the speed of the game constant."""
        last = time.perf_counter()
        due = 1.0
        while True:
            await asyncio.sleep(0)
            now = time.perf_counter()
            due += (now - last) * Settings.FPS
            last = now
            events = pygame.event.get()
            for event in events:
                self.events.handle(event)
            # The browser only starts sounds between frames, so it gets a turn after a tap, before the slow drawing.
            if due < 1 or any(event.type in PRESSES for event in events):
                continue
            for _ in range(min(int(due), MAX_CATCH_UP)):
                self.update()
            due %= 1
            self.draw()
            shown = time.perf_counter()
            self.view.stats.add(shown, shown - now)


asyncio.run(WebGame().run())
