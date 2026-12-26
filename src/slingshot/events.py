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

# Copyright (C) 2009 Marcus Dreier <m-rei@gmx.net>
# Copyright (C) 2010 Ryan Kavanagh <ryanakca@kubuntu.org>

import pygame
from pygame.locals import *

from slingshot.display import window_to_units
from slingshot.settings import Settings

class EventHandler:
    """ Passes keys, mouse and touches on to the game or its menus. """

    def __init__(self, game):
        self.game = game
        self.held_keys = set()

    def handle(self, event):
        if event.type == QUIT:
            self.game.quit()
        elif event.type == KEYDOWN:
            self.handle_key(event)
            self.game.preferences.save_changes()
        elif event.type == KEYUP:
            self.held_keys.discard(event.key)
        elif event.type in (MOUSEMOTION, MOUSEBUTTONDOWN, MOUSEBUTTONUP):
            self.handle_mouse(event)
        elif Settings.TOUCH and event.type in (FINGERDOWN, FINGERUP):
            self.handle_finger(event)

    def handle_key(self, event):
        repeated = event.key in self.held_keys
        self.held_keys.add(event.key)
        if repeated and event.key not in (K_UP, K_DOWN, K_LEFT, K_RIGHT):
            return
        if event.key == K_ESCAPE:
            self.game.menus.escape()
        elif self.game.menus.current is None:
            self.handle_game_key(event)
        else:
            self.handle_menu_key(event)

    def handle_game_key(self, event):
        if self.game.ai_turn():
            return

        if event.mod & KMOD_CTRL:
            p, a = 1, 0.25
        elif event.mod & KMOD_SHIFT:
            p, a = 25, 5
        elif event.mod & KMOD_ALT:
            p, a = 0.2, 0.05
        else:
            p, a = Settings.POWER_STEP, Settings.ANGLE_STEP

        if event.key in (K_RETURN, K_SPACE):
            self.game.fire()
        elif not self.game.round_over:
            if event.key == K_UP:
                self.game.change_power(p)
            elif event.key == K_DOWN:
                self.game.change_power(-p)
            elif event.key == K_LEFT:
                self.game.change_angle(-a)
            elif event.key == K_RIGHT:
                self.game.change_angle(a)

    def handle_menu_key(self, event):
        menu = self.game.menus.current
        if event.key == K_UP:
            menu.move(-1)
        elif event.key == K_DOWN:
            menu.move(1)
        elif event.key == K_LEFT:
            menu.adjust(-1)
        elif event.key == K_RIGHT:
            menu.adjust(1)
        elif event.key in (K_RETURN, K_SPACE):
            menu.activate()

    def to_units(self, pos):
        return window_to_units(pos, self.game.view.screen.get_size(), pygame.display.get_surface().get_size())

    def handle_finger(self, event):
        if event.type == FINGERUP:
            self.game.controls.release(event.finger_id)
        elif self.game.menus.current is None:
            width, height = pygame.display.get_surface().get_size()
            self.game.controls.press(event.finger_id, self.to_units((event.x * width, event.y * height)))

    def handle_mouse(self, event):
        if event.type == MOUSEBUTTONUP:
            self.game.controls.release("mouse")
            return
        pos = self.to_units(event.pos)
        if self.game.menus.current is None:
            # Touches also arrive as finger events.
            if (Settings.TOUCH and event.type == MOUSEBUTTONDOWN and event.button == BUTTON_LEFT
                    and not getattr(event, "touch", False)):
                self.game.controls.press("mouse", pos)
        elif event.type == MOUSEMOTION:
            self.game.menus.current.hover(pos)
        elif event.button == BUTTON_LEFT:
            self.game.menus.current.click(pos)
            self.game.preferences.save_changes()
