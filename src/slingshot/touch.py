#    This file is part of Slingshot.
#
# Slingshot is a two-dimensional strategy game where two players attempt to shoot one
# another through a section of space populated by planets.  The main feature of the
# game is that the shots, once fired, are affected by the gravity of the planets.

# Slingshot is Copyright 2007 Jonathan Musther and Bart Mak. It is released under the
# terms of the GNU General Public License version 2, or later if applicable.

# Slingshot is free software; you can redistribute it and/or modify it under the terms
# of the GNU General Public License as published by the Free Software Foundation; either
# version 2 of the License, or any later version.

# Slingshot is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY;
# without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
# See the GNU General Public License for more details.

# You should have received a copy of the GNU General Public License along with Slingshot;
# if not, write to
# the Free Software Foundation, Inc., 51 Franklin St, Fifth Floor, Boston, MA 02110-1301 USA
"""
On-screen buttons for phones. Positions are in playfield units, see display.py.
"""

import math

import pygame

from slingshot.display import px, write
from slingshot.menu import ACCENT, BUTTON, ON_ACCENT, PANEL_BORDER, TEXT, draw_box
from slingshot.settings import Settings

class TouchButton:
    def __init__(self, name, rect, action, repeats=False):
        """
        @param action: called when pressed
        @param repeats: whether to repeat the action while held

        """
        self.name = name
        self.rect = pygame.Rect(rect)
        self.action = action
        self.repeats = repeats

    def draw_symbol(self, surface, color):
        x, y = self.rect.center
        if self.name in ("left", "right"):
            d = 1 if self.name == "right" else -1
            pygame.draw.polygon(surface, color, [px(x - 10 * d, y - 16), px(x + 14 * d, y), px(x - 10 * d, y + 16)])
        elif self.name in ("less", "more"):
            pygame.draw.rect(surface, color, (px(x - 14, y - 3), px(28, 6)))
            if self.name == "more":
                pygame.draw.rect(surface, color, (px(x - 3, y - 14), px(6, 28)))
        elif self.name == "pause":
            for left in (x - 10, x + 3):
                pygame.draw.rect(surface, color, (px(left, y - 12), px(7, 24)))
        else:
            write(surface, "Fire", Settings.heading_font, color, center=(x, y))

    def draw(self, surface, held):
        draw_box(surface, self.rect, 12, ACCENT if held else BUTTON, PANEL_BORDER)
        self.draw_symbol(surface, ON_ACCENT if held else TEXT)

class TouchControls:
    # Ticks until a held button repeats, like a key
    DELAY = math.ceil(Settings.KEY_DELAY * Settings.FPS / 1000)

    def __init__(self, game):
        self.game = game
        self.held = {} # pointer -> [button, ticks]

        width, y = Settings.WIDTH, Settings.HEIGHT - 80
        self.buttons = [
            TouchButton("left", (10, y, 90, 70), lambda: game.change_angle(-Settings.ANGLE_STEP), True),
            TouchButton("right", (110, y, 90, 70), lambda: game.change_angle(Settings.ANGLE_STEP), True),
            TouchButton("less", (width - 320, y, 90, 70), lambda: game.change_power(-Settings.POWER_STEP), True),
            TouchButton("more", (width - 220, y, 90, 70), lambda: game.change_power(Settings.POWER_STEP), True),
            TouchButton("fire", (width - 120, y, 110, 70), game.fire),
            TouchButton("pause", (width - 230, 5, 70, 60), game.menus.escape),
        ]

    def button(self, name):
        return next(button for button in self.buttons if button.name == name)

    def gap_center(self):
        """ Return the middle of the space between the lower buttons. """
        return (self.button("right").rect.right + self.button("less").rect.left) / 2

    def available(self):
        """ Return the buttons that have an effect at the moment. """
        hidden = set()
        if self.game.round_over or self.game.firing or self.game.ai_turn():
            hidden |= {"left", "right", "less", "more"}
            if not self.game.round_over:
                hidden.add("fire")
        if Settings.FIXED_POWER:
            hidden |= {"less", "more"}
        return [button for button in self.buttons if button.name not in hidden]

    def press(self, pointer, pos):
        """ React to a finger or mouse button going down. """
        for button in self.available():
            if button.rect.collidepoint(pos):
                self.held[pointer] = [button, 0]
                button.action()
                return
        if self.game.round_over:
            self.game.fire()

    def release(self, pointer):
        self.held.pop(pointer, None)

    def release_all(self):
        self.held.clear()

    def update(self):
        """ Advance held buttons by one tick. """
        available = self.available()
        self.held = {pointer: hold for pointer, hold in self.held.items() if hold[0] in available}
        for hold in self.held.values():
            hold[1] += 1
            button, ticks = hold
            if button.repeats and ticks >= self.DELAY:
                button.action()

    def draw(self, surface):
        held = [button for button, _ in self.held.values()]
        for button in self.available():
            button.draw(surface, button in held)
