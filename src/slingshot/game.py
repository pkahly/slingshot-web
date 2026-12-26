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

import os
import sys
from random import choice, randint

import pygame

from slingshot.ai import AIPlayer
from slingshot.events import EventHandler
from slingshot.menus import Menus
from slingshot.particle import Missile, Particle
from slingshot.planet import Blackhole, Planet
from slingshot.player import Dummy, Player
from slingshot.preferences import SETTINGS_DIR, Preferences
from slingshot.settings import Settings
from slingshot.sounds import Sounds
from slingshot.touch import TouchControls
from slingshot.view import View

class Game:
    """ The rules, and the main loop. """

    VIEW = View

    def __init__(self):
        self.preferences = Preferences()
        self.view = self.VIEW(self.preferences.fullscreen)
        self.sounds = Sounds()
        self.clock = pygame.time.Clock()

        self.players = (Dummy(), Player(1), Player(2))
        self.ai = AIPlayer(self.players)
        self.missile = Missile()

        self.menus = Menus(self)
        self.controls = TouchControls(self)
        self.events = EventHandler(self)
        pygame.key.set_repeat(Settings.KEY_DELAY, Settings.KEY_REPEAT)

        self.q = False
        self.started = False

        self.game_init()

    def quit(self):
        self.q = True

    def start(self):
        """ Start a new game with the current preferences. """
        self.menus.close()
        self.preferences.save()
        self.game_init()

    def game_init(self):
        self.view.begin_game()
        self.new_game()
        self.round_init()

    def new_game(self):
        self.preferences.apply()

        self.player = randint(1, 2)
        self.round = 0
        self.players[1].reset_score()
        self.players[2].reset_score()
        self.game_over = False

    def round_init(self):
        if self.game_over:
            self.new_game()

        if Settings.RANDOM:
            Settings.BOUNCE = choice((True, False))
            Settings.FIXED_POWER = choice((True, False))

        self.round_over = False

        self.players[1].init()
        self.players[2].init()
        self.ai.reset()

        self.missile.flight = 0
        self.view.begin_round()

        self.firing = 0
        self.particlesystem = pygame.sprite.RenderPlain()

        self.planetsprites = self.create_planets()

        self.round += 1

        if self.players[1].score < self.players[2].score:
            self.player = 1
        elif self.players[2].score < self.players[1].score:
            self.player = 2

    def create_particlesystem(self, pos, n, size):
        if Settings.PARTICLES:
            if Settings.BOUNCE:
                n //= 2
            for i in range(n):
                self.particlesystem.add(Particle(pos, size))

    def create_planets(self):
        """Fill the level with either planets or black holes, whichever are switched on."""
        result = pygame.sprite.RenderPlain()
        kinds = [kind for kind in ((Planet, 2, Settings.MAX_PLANETS), (Blackhole, 1, Settings.MAX_BLACKHOLES))
                 if kind[2] > 0]
        if kinds:
            body, low, high = choice(kinds)
            for i in range(randint(min(low, high), high)):
                result.add(body(result))
        return result

    def change_angle(self, a):
        self.players[self.player].change_angle(a)

    def change_power(self, p):
        self.players[self.player].change_power(p)

    def ai_turn(self):
        return Settings.AI_PLAYER and self.player == 2 and not self.round_over

    def fire(self):
        if self.round_over:
            self.round_init()
        elif not self.firing:
            self.missile.launch(self.players[self.player], self.view.trails.begin(self.player))
            self.sounds.play("fire")
            self.players[self.player].attempts += 1
            self.last = self.player
            self.player = 0
            self.firing = 1

    def update_particles(self):
        if Settings.PARTICLES:
            for p in self.particlesystem:
                if p.update(self.planetsprites) == 0 or p.flight < 0:
                    if p.flight >= 0 and p.in_range() and p.get_size() == 10:
                        self.create_particlesystem(p.get_impact_pos(), Settings.n_PARTICLES_5, 5)
                    self.particlesystem.remove(p)

    def shots(self):
        """ Return how many shots both players have fired this round. """
        return sum(p.attempts for p in self.players[1:])

    def end_shot(self):
        self.player = 3 - self.last
        self.firing = 0
        # The last path of a round stays bright, as nobody has the next turn.
        if any(p.shot for p in self.players[1:]):
            return
        if self.shots() == Settings.MAX_TURNS:
            self.end_round_in_draw()
        else:
            self.view.trails.fade(self.last)
            self.view.trails.highlight(self.player)

    def update(self):
        if self.menus.current is not None:
            return
        self.started = True
        self.controls.update()

        self.update_particles()
        if self.firing:
            self.firing = self.missile.update(self.planetsprites, self.players)
            if self.missile.bounced:
                self.sounds.play("bounce")
            if self.missile.flight < 0 and not self.missile.visible():
                self.firing = 0
            if self.firing <= 0:
                # Collision between missile and planet (0) or
                # a black hole (-1).
                #
                # Don't create any particles when we hit a black
                # hole, the missile got sucked up.
                if self.firing == 0 and self.missile.visible():
                    self.create_particlesystem(self.missile.get_impact_pos(), Settings.n_PARTICLES_10, 10)
                    # A hit ship makes its own sound.
                    if not any(p.shot for p in self.players[1:]):
                        self.sounds.play("impact")
                elif self.firing == -1:
                    self.sounds.play("blackhole")
                self.end_shot()
        self.view.update(self.missile.get_pos() if self.firing else None)

        for player in self.players[1:]:
            if player.shot:
                player.update_explosion()
                if not self.round_over:
                    self.end_round(player)

        if self.ai_turn() and self.ai.update(self.planetsprites):
            self.fire()

    def finish_round(self):
        """ End the round, and the game if it was the last one. """
        self.round_over = True
        if self.round == Settings.MAX_ROUNDS:
            self.game_over = True
            self.view.announce()

    def end_round_in_draw(self):
        self.finish_round()
        if self.game_over:
            self.sounds.play("win")
        self.view.show_result(self, "The round is a draw", [], "No hit in %d turns, no points" % Settings.MAX_TURNS)

    def end_round(self, victim):
        self.finish_round()

        killed_self = self.last == victim.player
        rows = []
        if killed_self:
            message = "Player %d killed self" % victim.player
            score_message = "%d deducted from score" % Settings.SELFHIT
            victim.add_score(-Settings.SELFHIT)
            rows.append(("Hit self:", Settings.SELFHIT))
        else:
            shooter = self.players[self.last]
            message = "Player %d killed player %d" % (shooter.player, victim.player)
            bonus = {1: Settings.QUICKSCORE1, 2: Settings.QUICKSCORE2, 3: Settings.QUICKSCORE3}.get(shooter.attempts, 0)
            score = bonus + Settings.HITSCORE
            score_message = "%d added to score" % score
            shooter.add_score(score)
            rows += [("Hit opponent:", Settings.HITSCORE), ("Quickhit bonus:", bonus)]

        self.sounds.play("explosion", "win" if self.game_over else None)

        self.view.show_result(self, message, rows, score_message)

    def draw(self):
        self.view.draw(self)

    def run(self):
        while not self.q:
            self.clock.tick(Settings.FPS)

            for event in pygame.event.get():
                self.events.handle(event)
            self.update()
            self.draw()

        self.preferences.save()

def main():
    os.makedirs(SETTINGS_DIR, exist_ok=True)
    sys.stdout = sys.stderr = open(os.path.join(SETTINGS_DIR, "logfile.txt"), "w")
    Game().run()
