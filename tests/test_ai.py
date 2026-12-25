import random
import unittest
from unittest import mock

from support import GameTestCase, keydown

import pygame


class AITest(GameTestCase):
    def setUp(self):
        super().setUp()
        random.seed(1)
        self.game.preferences.ai_player = 2
        self.game.game_init()
        self.start()
        self.set_planets()
        self.place_ship(1, 300)
        self.place_ship(2, 300)
        self.game.player = 2
        self.game.ai.reset()

    def aim(self, n):
        ship = self.game.players[n]
        return ship.get_angle(), ship.get_power()

    def play_until(self, condition, limit=1000):
        for _ in range(limit):
            if condition():
                return
            self.game.update()
        self.fail("condition not reached")

    def test_fires_without_input(self):
        self.play_until(lambda: self.game.firing)
        self.assertEqual(self.game.last, 2)
        self.assertEqual(self.game.players[2].attempts, 1)

    def test_only_plays_the_right_ship(self):
        self.game.player = 1
        before = self.aim(1), self.aim(2)
        self.step(200)
        self.assertFalse(self.game.firing)
        self.assertEqual((self.aim(1), self.aim(2)), before)

    def test_does_nothing_when_off(self):
        self.Settings.AI_PLAYER = 0
        before = self.aim(2)
        self.step(200)
        self.assertFalse(self.game.firing)
        self.assertEqual(self.aim(2), before)

    def test_waits_while_paused(self):
        self.game.menus.escape()
        before = self.aim(2)
        self.step(200)
        self.assertFalse(self.game.firing)
        self.assertEqual(self.aim(2), before)

    def test_keys_do_not_control_the_ai(self):
        before = self.aim(2)
        with mock.patch.object(self.game, "update"):
            self.press(*map(keydown, (pygame.K_UP, pygame.K_LEFT, pygame.K_SPACE)))
        self.assertEqual(self.aim(2), before)
        self.assertFalse(self.game.firing)

    def test_waits_for_the_human_after_a_round(self):
        self.game.last = 1
        self.game.players[2].shot = True
        self.step(200)
        self.assertTrue(self.game.round_over)
        self.assertFalse(self.game.firing)
        self.press(keydown(pygame.K_SPACE))
        self.assertEqual(self.game.round, 2)
        self.assertFalse(self.game.round_over)

    def test_simulation_matches_the_real_shot(self):
        """A shot that hits in the simulation hits in the game, and nothing is hit before."""
        self.set_planets(self.planet((400, 300), 200, 73))
        ship, target = self.game.players[2], self.game.players[1]
        self.game.ai.begin_turn()
        shots = ((random.uniform(200, 340), random.uniform(100, 350)) for _ in range(2000))
        shot = next(s for s in shots if self.game.ai.miss_distance(s, self.game.planetsprites) == 0)
        self.assertFalse(target.shot or ship.shot)
        self.assertEqual(self.aim(2), (270, 100))
        ship.change_angle(shot[0] - ship.get_angle())
        ship.change_power(shot[1] - ship.get_power())
        self.game.fire()
        self.play_until(lambda: not self.game.firing)
        self.assertTrue(target.shot)

    def test_avoids_hitting_itself(self):
        self.Settings.BOUNCE = True
        self.game.players[1].rect.centery = 100
        self.game.ai.begin_turn()
        # Straight up, bouncing back onto the ship
        self.assertEqual(self.game.ai.miss_distance((0, 200), []), float("inf"))

    def test_wins_rounds_in_a_few_attempts(self):
        attempts = []
        for _ in range(15):
            self.game.round_init()
            self.game.round_over = False
            while not self.game.players[1].shot:
                self.game.player = 2
                self.play_until(lambda: self.game.firing)
                self.play_until(lambda: not self.game.firing, 5000)
                self.assertFalse(self.game.players[2].shot)
                self.assertLess(self.game.players[2].attempts, 40)
            attempts.append(self.game.players[2].attempts)
        self.assertLess(sum(attempts) / len(attempts), 8)
        self.assertGreater(max(attempts), 1)

    def test_harder_levels_simulate_more_shots(self):
        counts = []
        for level in (1, 2, 3):
            self.Settings.AI_PLAYER = level
            self.game.ai.reset()
            with mock.patch.object(self.game.ai, "miss_distance", return_value=100) as simulate:
                while not self.game.ai.update([]):
                    pass
            counts.append(simulate.call_count)
        self.assertEqual(counts, sorted(set(counts)))

    def test_every_level_can_be_chosen(self):
        from slingshot.ai import LEVELS, SHOTS_PER_TURN
        self.assertEqual(len(LEVELS), len(SHOTS_PER_TURN))

    def test_respects_fixed_power(self):
        self.Settings.FIXED_POWER = True
        self.place_ship(2, 300)
        self.play_until(lambda: self.game.firing)
        self.assertEqual(self.aim(2)[1], self.Settings.POWER)

    def test_starts_afresh_every_round(self):
        self.play_until(lambda: self.game.firing)
        self.assertIsNotNone(self.game.ai.previous)
        self.game.round_init()
        self.assertIsNone(self.game.ai.previous)


if __name__ == "__main__":
    unittest.main()
