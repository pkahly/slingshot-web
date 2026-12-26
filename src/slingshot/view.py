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

from slingshot.display import (WHITE, Camera, configure, cover, draw_sprites, present, px, rounded, scaled, shrink,
                               write)
from slingshot.general import get_data_path, load_image
from slingshot.menu import PANEL, PANEL_BORDER
from slingshot.settings import Settings
from slingshot.trails import Trails

class View:
    """ Draws the game, and owns everything that only matters for how it looks. """

    def __init__(self, fullscreen):
        pygame.display.init()
        pygame.font.init()

        self.desktop = self.desktop_size()
        self.screen = pygame.Surface(configure(self.desktop))

        font_path = get_data_path("FreeSansBold.ttf")
        Settings.font = pygame.font.Font(font_path, px(14))
        Settings.menu_font = pygame.font.Font(font_path, px(17))
        Settings.heading_font = pygame.font.Font(font_path, px(26))
        Settings.title_font = pygame.font.Font(font_path, px(72))
        Settings.hint_font = pygame.font.Font(font_path, px(12))
        Settings.round_font = pygame.font.Font(font_path, px(100))

        self.set_fullscreen(fullscreen)
        pygame.display.set_icon(load_image("icon64x64.png", (0, 0, 0))[0])
        pygame.display.set_caption('Slingshot')

        Settings.particle_image10 = scaled(load_image("explosion-10.png", (0, 0, 0))[0])
        Settings.particle_image5 = scaled(load_image("explosion-5.png", (0, 0, 0))[0])

        self.trails = Trails(self.screen.get_size())

        self.dim_screen = self.create_dim_surface(self.screen.get_size())

        self.background = cover(load_image("backdrop.png")[0], self.screen.get_size()).convert()
        self.camera = Camera()

    def desktop_size(self):
        return pygame.display.get_desktop_sizes()[0]

    def set_fullscreen(self, fullscreen):
        if fullscreen:
            pygame.display.set_mode(self.desktop, FULLSCREEN)
        else:
            width, height = self.screen.get_size()
            pygame.display.set_mode((width * 3 // 4, height * 3 // 4), RESIZABLE)

    def create_dim_surface(self, size):
        dim = pygame.Surface(size)
        dim.set_alpha(175)
        return dim.convert_alpha()

    def begin_game(self):
        self.bounce_count = 255
        self.bounce_count_inc = 7

    def begin_round(self):
        self.camera.reset()
        self.trails.clear()
        self.announce()

    def announce(self):
        """ Start showing the banner. """
        self.show_round = 100

    def update(self, missile_pos):
        """ Advance by one tick. The position is None without a missile. """
        self.camera.follow(missile_pos)

        self.bounce_count += self.bounce_count_inc
        if self.bounce_count > 255 or self.bounce_count < 125:
            self.bounce_count_inc *= -1
            self.bounce_count += 2 * self.bounce_count_inc

    def draw(self, game):
        self.screen.blit(self.background, (0, 0))

        zoom = self.camera.zoom
        draw_sprites(self.screen, game.planetsprites, zoom)
        trails = shrink(self.trails.shown, zoom)
        field_rect = trails.get_rect(center=self.screen.get_rect().center)
        self.screen.blit(trails, field_rect, special_flags=BLEND_RGB_MAX)
        if Settings.BOUNCE:
            pygame.draw.rect(self.screen, (self.bounce_count, 0, 0), field_rect, px(4))
        elif zoom > 1:
            pygame.draw.rect(self.screen, (150, 150, 150), field_rect, px(1))
        draw_sprites(self.screen, game.players[1:], zoom)
        if Settings.PARTICLES:
            draw_sprites(self.screen, game.particlesystem, zoom)
        if game.firing:
            draw_sprites(self.screen, [game.missile], zoom)

        if game.menus.current is None:
            self.draw_status(game)
        else:
            self.screen.blit(self.dim_screen, (0, 0))
            game.menus.current.draw(self.screen)

        pygame.mouse.set_visible(game.menus.current is not None)
        present(self.screen, pygame.display.get_surface())
        pygame.display.flip()

    def draw_status(self, game):
        """ Draw scores, aim and messages. """
        game.players[1].draw_status(self.screen)
        game.players[2].draw_status(self.screen)

        if not game.round_over:
            game.players[game.player].draw_info(self.screen)
            game.players[game.player].draw_line(self.screen, self.camera.zoom)
        elif game.game_over and self.show_round > 30:
            self.draw_banner("Game Over", 15)
        else:
            rect = self.end_round_msg.get_rect(center=self.screen.get_rect().center)
            self.screen.blit(self.end_round_msg, rect)

        if game.firing:
            game.missile.draw_status(self.screen)
        elif game.started:
            text = "Round %d" % game.round
            if Settings.MAX_ROUNDS > 0:
                text += " of %d" % Settings.MAX_ROUNDS
            if Settings.MAX_TURNS > 0 and not game.round_over:
                text += "  ·  Turn %d of %d" % (game.shots() + 1, Settings.MAX_TURNS)
            x = game.controls.gap_center() if Settings.TOUCH else Settings.WIDTH / 2
            write(self.screen, text, Settings.font, WHITE, midbottom=(x, Settings.HEIGHT - 6))

        if game.started and not game.game_over and self.show_round > 30:
            self.draw_banner("Round %d" % game.round, 25)

        if Settings.TOUCH:
            game.controls.draw(self.screen)

    def draw_banner(self, text, zoom):
        """ Draw one frame of a large text that grows and fades out. """
        txt = Settings.round_font.render(text, 1, WHITE)
        banner = pygame.Surface(txt.get_size()).convert_alpha()
        banner.blit(txt, (0, 0))
        banner = banner.convert()
        banner.set_alpha(2 * self.show_round - 60)
        banner.set_colorkey((0, 0, 0))
        banner = banner.convert_alpha()

        w, h = banner.get_size()
        s = (100 - self.show_round) * h / zoom
        banner = pygame.transform.scale(banner, (int(w // h * s), int(s)))
        self.screen.blit(banner, banner.get_rect(center=self.screen.get_rect().center))
        self.show_round /= 1.04

    def show_result(self, game, message, rows, score_message):
        """ Prepare the summary that is shown until the next round. """
        top = 78 if game.game_over else 28
        score_y = top + 32 + 20 * len(rows) + 20
        prompt_y = score_y + (80 if game.game_over else 40)

        result = rounded(px(450, prompt_y + 50), px(14), PANEL, PANEL_BORDER).copy()

        def add(text, font=Settings.font, **position):
            write(result, text, font, WHITE, **position)

        if game.game_over:
            add("Game over", Settings.menu_font, midtop=(224, 28))
        add(message, midtop=(224, top))
        for i, (label, value) in enumerate(rows):
            y = top + 37 + 20 * i
            add(label, topleft=(50, y))
            add("%d" % value, topright=(399, y))
        add(score_message, midtop=(224, score_y))

        if game.game_over:
            score1, score2 = game.players[1].score, game.players[2].score
            if score1 == score2:
                text = "The game has ended in a tie"
            else:
                text = "Player %d has won the game" % (1 if score1 > score2 else 2)
            Settings.font.set_bold(True)
            add(text, midtop=(224, score_y + 40))
            Settings.font.set_bold(False)

        prompt = "Tap anywhere for a new %s" if Settings.TOUCH else "Press fire for a new %s or escape for the menu"
        add(prompt % ("game" if game.game_over else "round"), midtop=(224, prompt_y))

        self.end_round_msg = result
