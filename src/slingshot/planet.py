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

import math
from random import choice, randint

import pygame

from slingshot.display import px
from slingshot.general import load_image
from slingshot.settings import Settings

class Body(pygame.sprite.Sprite):
    """ Something with gravity, placed at random. """

    # Multiple of the normal distance kept from the screen edges
    EDGE_FACTOR = 1

    def place(self, planets):
        """
        Pick a mass, radius and position away from the given planets.

        """
        while True:
            self.mass = self.random_mass()
            self.r = self.radius()
            x = self.EDGE_FACTOR * Settings.PLANET_SHIP_DISTANCE + round(self.r)
            y = self.EDGE_FACTOR * Settings.PLANET_EDGE_DISTANCE + round(self.r)
            self.pos = (randint(x, Settings.WIDTH - x), randint(y, Settings.HEIGHT - y))
            if all(math.dist(self.pos, p.get_pos()) >=
                   (self.r + p.get_radius()) * 1.5 + 0.1 * (self.mass + p.get_mass()) for p in planets):
                return

    def get_radius(self):
        return self.r

    def get_mass(self):
        return self.mass

    def get_pos(self):
        return self.pos

class Planet(Body):
    type = "Planet"

    def __init__(self, planets):
        """
        Initialize a Planet.

        @param planets: the planets already in play

        """
        pygame.sprite.Sprite.__init__(self)

        used = [p.get_n() for p in planets]
        self.n = choice([n for n in range(1, 9) if n not in used])
        self.place(planets)

        s = px(2 * self.r / 0.96)
        image, _ = load_image("planet_%d.png" % self.n, (0,0,0))
        self.image = pygame.transform.smoothscale(image, (s, s))

    def random_mass(self):
        return randint(8, 512)

    def radius(self):
        # between 25 and 100 when mass is between 8 and 512
        return self.mass**(1.0/3.0) * 12.5

    def get_n(self):
        return self.n

class Blackhole(Body):
    type = "Blackhole"

    # The gravity is massive, so stay further from the ships.
    EDGE_FACTOR = 3

    def __init__(self, planets):
        pygame.sprite.Sprite.__init__(self)
        self.place(planets)
        self.image = pygame.Surface((2, 2))
        self.image.set_alpha(0)

    def random_mass(self):
        # Not physically accurate, just heavier than the largest planet.
        return randint(600, 700)

    def radius(self):
        return 1
