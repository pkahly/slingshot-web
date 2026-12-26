"""The sound files, which tools/make_sounds.py generates, and when they are played."""
import unittest
from array import array
from unittest import mock

from support import ROOT, GameTestCase

import pygame

DATA = ROOT / "src" / "slingshot" / "data"
RATE = 44100
# Shortest and longest duration in seconds
SOUNDS = {
    "fire": (0.1, 0.25),
    "bounce": (0.1, 0.3),
    "impact": (0.3, 0.8),
    "blackhole": (0.6, 1.2),
    "explosion": (1.0, 2.0),
    "win": (1.0, 2.5),
}


class SoundFilesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.mixer.quit()
        pygame.mixer.init(RATE, -16, 1, allowedchanges=0)
        cls.addClassCleanup(pygame.mixer.quit)
        cls.samples = {name: array("h", pygame.mixer.Sound(str(DATA / (name + ".ogg"))).get_raw()) for name in SOUNDS}

    def loudness(self, name):
        samples = self.samples[name]
        return (sum(s * s for s in samples) / len(samples)) ** 0.5

    def test_duration(self):
        for name, samples in self.samples.items():
            with self.subTest(name):
                shortest, longest = SOUNDS[name]
                self.assertTrue(shortest <= len(samples) / RATE <= longest, len(samples) / RATE)

    def test_audible_without_clipping(self):
        for name, samples in self.samples.items():
            with self.subTest(name):
                peak = max(map(abs, samples))
                self.assertGreater(peak, 0.2 * 32767)
                self.assertLess(peak, 0.99 * 32767)

    def test_starts_and_ends_without_a_click(self):
        for name, samples in self.samples.items():
            with self.subTest(name):
                self.assertLess(max(map(abs, samples[:5])), 0.05 * 32767)
                self.assertLess(max(map(abs, samples[-50:])), 0.02 * 32767)

    def test_no_constant_offset(self):
        for name, samples in self.samples.items():
            with self.subTest(name):
                self.assertLess(abs(sum(samples) / len(samples)), 0.01 * 32767)

    def test_explosion_is_louder_than_a_bounce(self):
        self.assertGreater(self.loudness("explosion"), self.loudness("bounce"))

    def test_soft(self):
        for name, samples in self.samples.items():
            with self.subTest(name):
                self.assertLess(max(map(abs, samples)), 0.65 * 32767)
                # Steep steps between samples sound harsh.
                steps = sum((b - a) ** 2 for a, b in zip(samples, samples[1:])) / len(samples)
                self.assertLess(steps ** 0.5, 0.25 * self.loudness(name))

    def test_shot_falls_quickly_from_a_high_pitch(self):
        def pitch(start, end):
            samples = self.samples["fire"][int(start * RATE):int(end * RATE)]
            return sum((a < 0) != (b < 0) for a, b in zip(samples, samples[1:])) / 2 / (end - start)

        self.assertGreater(pitch(0, 0.03), 1500) # Hz
        self.assertLess(pitch(0.1, 0.15), 900)

    def test_small_download(self):
        self.assertLess(sum((DATA / (name + ".ogg")).stat().st_size for name in SOUNDS), 100_000)


class SoundsTest(GameTestCase):
    def setUp(self):
        super().setUp()
        self.play = self.enterContext(mock.patch.object(self.game.sounds, "play"))

    def played(self):
        return [call.args for call in self.play.call_args_list]

    def shoot(self, *planets, angle=90, ships=(500, 100), ticks=200):
        """Player 1 fires. Return the sounds until the shot ends."""
        self.start()
        self.set_planets(*planets)
        for n, y in enumerate(ships, 1):
            self.place_ship(n, y)
        self.game.player = 1
        self.game.players[1].angle = angle
        self.game.fire()
        for _ in range(ticks):
            self.step()
            if not self.game.firing:
                break
        return self.played()

    def test_shot_into_a_planet(self):
        self.assertEqual(self.shoot(self.planet((400, 500))), [("fire",), ("impact",)])

    def test_shot_into_a_black_hole(self):
        self.assertEqual(self.shoot(self.blackhole((400, 500))), [("fire",), ("blackhole",)])

    def test_shot_that_leaves_the_game(self):
        self.assertEqual(self.shoot(), [("fire",)])

    def test_missile_bounces(self):
        self.Settings.BOUNCE = True
        self.shoot(ticks=90)
        self.assertEqual(self.played(), [("fire",), ("bounce",)])

    def test_debris_bounces_silently(self):
        from slingshot.particle import Particle
        self.Settings.BOUNCE = True
        self.start()
        self.set_planets()
        debris = Particle((5, 300), 10)
        debris.v = (-20, 0)
        self.game.particlesystem.add(debris)
        self.step(2)
        self.assertGreater(debris.v[0], 0)
        self.assertEqual(self.played(), [])

    def test_hit_explodes_once(self):
        self.fire_at_opponent()
        self.step(10)
        self.assertEqual(self.played(), [("fire",), ("explosion", None)])

    def test_last_hit_of_a_match(self):
        self.Settings.MAX_ROUNDS = 1
        self.fire_at_opponent()
        self.step(10)
        self.assertEqual(self.played(), [("fire",), ("explosion", "win")])

    def test_draw(self):
        for rounds, expected in ((0, [("fire",)]), (1, [("fire",), ("win",)])):
            with self.subTest(rounds=rounds):
                self.game.game_init()
                self.play.reset_mock()
                self.Settings.MAX_ROUNDS, self.Settings.MAX_TURNS = rounds, 1
                self.assertEqual(self.shoot(), expected)

    def test_next_round_does_not_sound_like_a_shot(self):
        self.fire_at_opponent()
        self.play.reset_mock()
        self.game.fire()
        self.assertEqual(self.played(), [])


class PlayTest(GameTestCase):
    def setUp(self):
        super().setUp()
        self.stop()

    def stop(self):
        # Stopping a channel starts the sound in its queue.
        pygame.mixer.stop()
        pygame.mixer.stop()

    def test_every_sound_plays(self):
        for name in SOUNDS:
            with self.subTest(name):
                self.stop()
                self.game.sounds.play(name)
                self.assertTrue(pygame.mixer.get_busy())

    def test_second_sound_follows_the_first(self):
        self.game.sounds.play("explosion", "win")
        playing = [pygame.mixer.Channel(i) for i in range(pygame.mixer.get_num_channels())]
        playing = [channel for channel in playing if channel.get_busy()]
        self.assertEqual(len(playing), 1)
        self.assertIsNotNone(playing[0].get_queue())

    def test_silent_when_switched_off(self):
        self.Settings.SOUND = False
        self.game.sounds.play("fire")
        self.assertFalse(pygame.mixer.get_busy())

    def test_game_runs_without_an_audio_device(self):
        pygame.mixer.quit()
        with mock.patch("pygame.mixer.init", side_effect=pygame.error("No such device")):
            self.game = self.new_game(self.DESKTOP)
        self.fire_at_opponent()

    def test_game_runs_when_every_channel_is_busy(self):
        for _ in range(2 * pygame.mixer.get_num_channels()):
            self.game.sounds.play("explosion", "win")


if __name__ == "__main__":
    unittest.main()
