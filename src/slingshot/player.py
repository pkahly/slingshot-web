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

from slingshot.display import WHITE, draw_line, project, px, write
from slingshot.general import load_image
from slingshot.settings import Settings

# Size of a ship's image. Its file has one per eighth of a turn, next to each other.
SIZE = WIDTH, HEIGHT = 40, 33
FRAMES = 8
FRAME_ANGLE = 360 / FRAMES

class Player(pygame.sprite.Sprite):

    def __init__(self, n):
        pygame.sprite.Sprite.__init__(self)
        self.player = n
        self.score = 0
        self.load_images()
        self.init()

    def load_images(self):
        self.explosion = load_image("explosion.png", (0, 0, 0))[0]
        if self.player == 1:
            self.frames = load_image("red_ship.png", (0, 0, 0))[0]
            self.color = (209, 170, 133)
            self.gun_distance = 22 # from the center
        else:
            self.frames = load_image("blue_ship.png", (0, 0, 0))[0]
            self.color = (132, 152, 192)
            self.gun_distance = 23

    def init(self):
        """ Get ready for a round. """
        self.power = Settings.POWER if Settings.FIXED_POWER else 100
        self.shot = False
        self.attempts = 0
        self.explosion_age = 0
        self.rotation = 0.01 # clockwise, since the start of the round

        self.rect = pygame.Rect((0, 0), SIZE)
        if self.player == 1:
            self.angle = 90
            self.rect.midleft = (20, randint(100, 500))
        else:
            self.angle = 270
            self.rect.midright = (Settings.WIDTH - 20, randint(100, 500))
        self.set_image(self.frame(0), 0)

    def frame(self, n):
        return self.frames.subsurface((n * WIDTH, 0), SIZE)

    def set_image(self, image, rotation):
        # The shape decides about hits, independently of the display scale.
        self.shape = pygame.transform.rotozoom(image, rotation, 1.0) if rotation else image
        self.image = pygame.transform.rotozoom(image, rotation, Settings.SCALE)

    def reset_score(self):
        self.score = 0

    def add_score(self, score):
        self.score += score

    def get_color(self):
        return self.color

    def change_angle(self, a):
        self.angle = (self.angle + a) % 360
        self.rotation = (self.rotation + a) % 360

        center = self.rect.center
        self.set_image(self.blend_frames(), -self.rotation)
        self.rect = self.shape.get_rect(center=center)

    def blend_frames(self):
        """ Mix the two images closest to the current rotation, so that the light changes smoothly. """
        n1 = round((self.rotation + FRAME_ANGLE / 2) / FRAME_ANGLE - 0.49) % FRAMES
        n2 = round(self.rotation / FRAME_ANGLE - 0.49) % FRAMES
        if n1 == n2:
            n2 = (n2 + 1) % FRAMES
            weight = (self.rotation - n1 * FRAME_ANGLE) / FRAME_ANGLE
        else:
            weight = ((n2 + 1) * FRAME_ANGLE - self.rotation) / FRAME_ANGLE

        overlay = pygame.Surface(SIZE).convert_alpha()
        overlay.blit(self.frame(n2).convert_alpha(), (0, 0))
        overlay = overlay.convert()
        overlay.set_alpha(round(255 * weight))
        overlay.set_colorkey((0, 0, 0))

        result = self.frame(n1).convert_alpha()
        result.blit(overlay.convert_alpha(), (0, 0))
        return result

    def change_power(self, p):
        if not Settings.FIXED_POWER:
            self.power = max(0, min(Settings.MAXPOWER, self.power + p))

    def get_pos(self):
        return self.rect.center

    def get_angle(self):
        return self.angle

    def get_power(self):
        return self.power

    def ahead(self, pos, distance):
        """ Return the position at a distance from another, in the direction of the aim. """
        angle = math.radians(self.angle)
        return pos[0] + distance * math.sin(angle), pos[1] - distance * math.cos(angle)

    def get_launchpoint(self):
        return self.ahead(self.rect.center, self.gun_distance)

    def draw_info(self, screen):
        write(screen, "Angle: %3.2f" % self.angle, Settings.font, WHITE, topleft=(Settings.WIDTH / 2 - 110, 5))
        write(screen, "Power: %3.1f" % self.power, Settings.font, WHITE, topleft=(Settings.WIDTH / 2 + 3, 5))

    def draw_status(self, screen):
        if self.player == 1:
            write(screen, "Player 1  --  %d" % self.score, Settings.font, self.color, topleft=(5, 5))
        else:
            write(screen, "%d  --  Player 2" % self.score, Settings.font, self.color, topright=(Settings.WIDTH - 6, 5))

    def update_explosion(self):
        """ Show the next step of an explosion that grows and shrinks again. """
        self.explosion_age += 1
        size = self.explosion_age * (6 - self.explosion_age) * 100 // 9
        if size >= 0:
            self.image = pygame.transform.scale(self.explosion, px(size, size))

    def draw_line(self, screen, zoom=1):
        """ Draw the aiming line out of the ship's gun. """
        start = self.get_launchpoint()
        draw_line(screen, self.color, project(start, zoom), project(self.ahead(start, self.power), zoom))

    def hit(self, pos):
        """ Return whether a position is inside the ship, which then counts as shot. """
        if not self.rect.collidepoint(pos):
            return False

        x, y = round(pos[0] - self.rect.left), round(pos[1] - self.rect.top)
        if x <= 1 or y <= 1 or self.shape.get_at((x - 1, y - 1)) == (0, 0, 0, 0):
            return False
        self.shot = True
        return True

class Dummy(Player):
    """ Takes the place of the current player while a missile flies. """

    def __init__(self):
        pygame.sprite.Sprite.__init__(self)
        self.player = 0
        self.shot = False

    def draw_line(self, screen, zoom=1):
        pass

    def change_angle(self, a):
        pass

    def change_power(self, p):
        pass

    def draw_info(self, screen):
        pass
