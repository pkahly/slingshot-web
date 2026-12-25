"""The game in a browser. Built by web/build.sh, which adds the desktop script as game.py."""
import asyncio
import platform
import time

import pygame

import game
from slingshot.display import FrameStats, phone_frame
from slingshot.menu import write
from slingshot.settings import Settings

# Drawing takes most of the time on a phone, so there are fewer pixels than the screen has.
screen = platform.window.screen
SIZE = phone_frame((screen.width, screen.height), 960 * 540)
MAX_CATCH_UP = 4 # updates per drawn frame

Settings.WEB = True
# Whether the main pointer is a finger rather than a mouse
Settings.TOUCH = bool(platform.window.matchMedia("(pointer: coarse)").matches)
Settings.AI_PLAYER = 2


class WebGame(game.Game):
    def __init__(self):
        self.stats = FrameStats()
        super().__init__()

    def set_fullscreen(self, fullscreen):
        self.fullscreen = fullscreen
        pygame.display.set_mode(SIZE)

    def draw_status(self):
        super().draw_status()
        write(self.screen, self.stats.text, Settings.font, (255, 255, 0), midtop=(Settings.WIDTH / 2, 30))

    async def run(self):
        """Draw as often as the browser allows, at most once per update, and keep the speed of the game constant."""
        last = time.perf_counter()
        due = 1.0
        while True:
            await asyncio.sleep(0)
            now = time.perf_counter()
            due += (now - last) * Settings.FPS
            last = now
            if due < 1:
                continue
            for event in pygame.event.get():
                self.handle_event(event)
            for _ in range(min(int(due), MAX_CATCH_UP)):
                self.update()
            due %= 1
            self.draw()
            shown = time.perf_counter()
            self.stats.add(shown, shown - now)


pygame.display.get_desktop_sizes = lambda: [SIZE]
asyncio.run(WebGame().run())
