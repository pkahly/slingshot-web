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
import copy
import math
import random

from slingshot.particle import Missile
from slingshot.settings import Settings

# Names and strengths of the values of Settings.AI_PLAYER
LEVELS = ("Off", "Easy", "Medium", "Hard")
SHOTS_PER_TURN = (0, 5, 12, 40)

class AIPlayer:
    """
    Plays the ship on the right.

    Every turn it simulates a limited number of shots, one per update, and fires
    the best. Later turns also try variations of the previous shot, so it homes in.
    A shot is a pair of angle and power.
    """

    MIN_POWER = 100
    MAX_DEVIATION = 75 # degrees from pointing at the other side
    ANGLE_SPREAD = 6
    POWER_SPREAD = 15

    # Largest change per update while aiming
    ANGLE_STEP = 4
    POWER_STEP = 10

    def __init__(self, players):
        self.players = players
        self.missile = Missile()
        self.reset()

    def reset(self):
        """ Forget everything about the current round. """
        self.previous = None
        self.begin_turn()

    def begin_turn(self):
        self.simulated = 0
        self.best = None
        self.best_distance = math.inf

    def update(self, planets):
        """ Think or aim for one frame. Return whether to fire. """
        if self.simulated < SHOTS_PER_TURN[Settings.AI_PLAYER] and self.best_distance > 0:
            self.think(planets)
            return False
        if not self.aim():
            return False
        self.previous = self.best
        self.begin_turn()
        return True

    def think(self, planets):
        shot = self.pick_shot()
        distance = self.miss_distance(shot, planets)
        if self.best is None or distance < self.best_distance:
            self.best, self.best_distance = shot, distance
        self.simulated += 1

    def pick_shot(self):
        if self.previous and self.simulated % 2:
            angle, power = self.previous
            return (random.gauss(angle, self.ANGLE_SPREAD) % 360,
                    max(self.MIN_POWER, min(Settings.MAXPOWER, random.gauss(power, self.POWER_SPREAD))))
        return (270 + random.uniform(-self.MAX_DEVIATION, self.MAX_DEVIATION),
                random.uniform(self.MIN_POWER, Settings.MAXPOWER))

    def miss_distance(self, shot, planets):
        """ Simulate a shot. Return how close it gets to the opponent: 0 for a hit, infinity for hitting itself. """
        players = [copy.copy(p) for p in self.players]
        _, opponent, ship = players
        self.turn(ship, shot)
        self.missile.launch(ship, ())
        closest = math.inf
        while self.missile.update(planets, players) == 1 and self.missile.flight >= 0:
            closest = min(closest, math.dist(self.missile.get_pos(), opponent.get_pos()))
        if ship.shot:
            return math.inf
        return 0 if opponent.shot else closest

    def turn(self, ship, shot, angle_step=math.inf, power_step=math.inf):
        """ Move the aim of a ship towards a shot, by at most the given steps. """
        angle = (shot[0] - ship.get_angle() + 180) % 360 - 180
        power = shot[1] - ship.get_power()
        ship.change_angle(max(-angle_step, min(angle_step, angle)))
        ship.change_power(max(-power_step, min(power_step, power)))
        return abs(angle) <= angle_step and (Settings.FIXED_POWER or abs(power) <= power_step)

    def aim(self):
        """ Move the ship towards the best shot. Return whether it is ready. """
        return self.turn(self.players[2], self.best, self.ANGLE_STEP, self.POWER_STEP)
