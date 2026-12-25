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
from random import randint

import pygame

from slingshot.display import WHITE, draw_line, scaled, write
from slingshot.general import get_intersect, load_image
from slingshot.settings import Settings

def velocity(speed, angle):
    """ Return the change of position per tick. The angle is in radians, clockwise from the top. """
    return 0.1 * speed * math.sin(angle), -0.1 * speed * math.cos(angle)

class Particle(pygame.sprite.Sprite):
    """ A piece of debris, either big (10) or small (5). """

    def __init__(self, pos=(0.0, 0.0), size=10):
        pygame.sprite.Sprite.__init__(self)
        self.pos = pos
        self.impact_pos = pos
        self.size = size
        self.flight = Settings.MAX_FLIGHT

        angle = randint(0, 359) # any direction
        if size == 5:
            self.image = Settings.particle_image5
            speed = randint(Settings.PARTICLE_5_MINSPEED, Settings.PARTICLE_5_MAXSPEED)
        else:
            self.image = Settings.particle_image10
            speed = randint(Settings.PARTICLE_10_MINSPEED, Settings.PARTICLE_10_MAXSPEED)
        self.v = velocity(speed, angle)

    def update(self, planets):
        """
        Fly for one tick.

        @return: -1 if we've hit a black hole
             0 if we've hit a planet or left the game
             1 otherwise

        """
        self.flight -= 1
        self.last_pos = self.pos

        self.accelerate(planets)
        self.pos = (self.pos[0] + self.v[0], self.pos[1] + self.v[1])

        if not self.in_range():
            return 0
        result = self.collide(planets)
        if result == 1 and Settings.BOUNCE:
            self.bounce()
        return result

    def accelerate(self, planets):
        """ Change the velocity by the gravity of the planets, g * mass / distance**2 each. """
        for p in planets:
            x, y = p.get_pos()
            dx, dy = self.pos[0] - x, self.pos[1] - y
            squared = dx**2 + dy**2
            pull = Settings.g * p.get_mass()
            cubed = squared * math.sqrt(squared)
            if cubed:
                a = (pull * dx / cubed, pull * dy / cubed)
            else:
                # There is no direction at the center, so throw the particle out of the game.
                a = (10000, 10000)
            self.v = (self.v[0] - a[0], self.v[1] - a[1])

    def collide(self, planets):
        """ Stop at a planet or black hole. Return the same as update. """
        for p in planets:
            center = p.get_pos()
            squared = (self.pos[0] - center[0])**2 + (self.pos[1] - center[1])**2
            if p.type == "Blackhole":
                if squared <= p.get_mass():
                    self.pos = self.impact_pos = center
                    return -1
            elif squared <= p.get_radius()**2:
                self.pos = self.impact_pos = get_intersect(center, p.get_radius(), self.last_pos, self.pos)
                return 0
        return 1

    def bounce(self):
        """ Reflect off the edges of the playfield. """
        for axis, size in enumerate((Settings.WIDTH, Settings.HEIGHT)):
            wall = max(0, min(size - 1, self.pos[axis]))
            if wall != self.pos[axis]:
                # Move back to where the path crosses the wall.
                other = 1 - axis
                pos, v = [0, 0], list(self.v)
                pos[axis] = wall
                pos[other] = self.last_pos[other] + ((self.pos[other] - self.last_pos[other])
                                                     * (wall - self.last_pos[axis])
                                                     / (self.pos[axis] - self.last_pos[axis]))
                v[axis] = -v[axis]
                self.pos, self.v = tuple(pos), tuple(v)

    def in_range(self):
        width, height = Settings.WIDTH, Settings.HEIGHT
        return pygame.Rect(-width, -height, 3 * width, 3 * height).collidepoint(self.pos)

    def visible(self):
        """ Return whether the particle is within the playing area. """
        return pygame.Rect(0, 0, Settings.WIDTH, Settings.HEIGHT).collidepoint(self.pos)

    def get_pos(self):
        return self.pos

    def get_impact_pos(self):
        return self.impact_pos

    def get_size(self):
        return self.size

class Missile(Particle):

    def __init__(self):
        Particle.__init__(self)
        self.image = scaled(load_image("shot.png", (0, 0, 0))[0])
        self.bounced = False # during the latest tick

    def launch(self, player, trail_screens):
        """ Fire from a player's ship. The path is drawn on each of the given surfaces. """
        self.trail_screens = trail_screens
        self.trail_color = player.get_color()
        self.flight = Settings.MAX_FLIGHT
        self.pos = player.get_launchpoint()
        self.v = velocity(player.get_power(), math.radians(player.get_angle()))

    def bounce(self):
        v = self.v
        Particle.bounce(self)
        self.bounced = self.v != v

    def update_players(self, players):
        """ Stop at a ship. Return 0 if one was hit and 1 otherwise. """
        # A bounce has already changed the velocity.
        dx, dy = self.pos[0] - self.last_pos[0], self.pos[1] - self.last_pos[1]
        for i in range(10):
            pos = (self.last_pos[0] + i * 0.1 * dx, self.last_pos[1] + i * 0.1 * dy)
            if any([player.hit(pos) for player in players[1:]]):
                self.pos = self.impact_pos = pos
                return 0
        return 1

    def draw_status(self, screen):
        text = "Timeout in %d" % self.flight if self.flight >= 0 else "Shot timed out..."
        write(screen, text, Settings.font, WHITE, midbottom=(Settings.WIDTH / 2, Settings.HEIGHT - 6))

    def update(self, planets, players):
        self.bounced = False
        result = Particle.update(self, planets) * self.update_players(players)
        # Nothing is drawn when the missile enters a black hole.
        if result != -1:
            for screen in self.trail_screens:
                draw_line(screen, self.trail_color, self.last_pos, self.pos)
        return result
