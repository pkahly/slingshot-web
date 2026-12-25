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
from pygame.locals import BLEND_RGB_MULT

class Trails:
    """ The paths of all shots, with the latest one of each player at full brightness. """

    def __init__(self, size):
        self.shown = pygame.Surface(size).convert()
        self.shown.set_colorkey((0, 0, 0))
        self.latest = {1: self.shown.copy(), 2: self.shown.copy()}

    def clear(self):
        for trail in (self.shown, *self.latest.values()):
            trail.fill((0, 0, 0))

    def begin(self, player):
        """ Replace the latest path of a player. Return the surfaces to draw the new one on. """
        self.fade(player)
        self.latest[player].fill((0, 0, 0))
        return self.shown, self.latest[player]

    def fade(self, player):
        """ Fade the latest path of a player. """
        trail = self.latest[player].copy()
        trail.fill((125, 125, 125), special_flags=BLEND_RGB_MULT)
        self.shown.blit(trail, (0, 0))

    def highlight(self, player):
        """ Show the latest path of a player at full brightness. """
        self.shown.blit(self.latest[player], (0, 0))
