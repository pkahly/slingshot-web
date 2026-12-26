import runpy
import unittest
from unittest import mock

from support import SCRIPT, SETTINGS_DIR, GameTestCase, keydown

import pygame


class GameTest(GameTestCase):
    def test_direct_hit_scores_and_explodes(self):
        self.fire_at_opponent()
        # hit 1500 + first-shot bonus 500
        self.assertEqual(self.game.players[1].score, 2000)
        self.assertEqual(self.game.players[2].score, 0)
        self.step(150)
        self.game.fire()
        self.assertEqual(self.game.round, 2)
        self.assertFalse(self.game.round_over)

    def test_game_over_after_last_round(self):
        self.game.preferences.max_rounds = 1
        self.game.game_init()
        self.fire_at_opponent()
        self.step(150)
        self.assertTrue(self.game.game_over)

    def test_shot_into_planet_ends_turn_with_particles(self):
        self.start()
        self.set_planets(self.planet((200, 300)))
        self.place_ship(1, 300)
        self.game.player = 1
        self.game.fire()
        for _ in range(50):
            self.step()
            if not self.game.firing:
                break
        self.assertEqual(self.game.player, 2)
        self.assertGreater(len(self.game.particlesystem), 0)
        self.step(30)

    def test_camera_follows_an_offscreen_shot(self):
        self.start()
        self.set_planets()
        self.place_ship(1, 300)
        self.game.players[1].change_angle(-90)
        self.game.player = 1
        self.game.fire()
        zooms = []
        while self.game.firing:
            self.step()
            zooms.append(self.game.view.camera.zoom)
        self.assertEqual(zooms[0], 1)
        self.assertGreater(max(zooms), 2.5)
        self.step(200)
        self.assertEqual(self.game.view.camera.zoom, 1)

    def test_latest_path_of_the_current_player_stands_out(self):
        self.start()
        self.set_planets()
        self.game.view.background.fill((0, 0, 0))
        self.game.view.show_round = 0
        ships = self.place_ship(1, 150), self.place_ship(2, 450)

        def shoot():
            self.game.fire()
            self.step(20)

        def end_shot():
            self.game.end_shot()
            self.game.firing = 0
            self.game.draw()

        def colors():
            return [self.game.view.screen.get_at(pos)[:3] for pos in ((200, 150), (600, 450))]

        def faded(ship):
            return tuple(c * 125 // 255 for c in ship.color)

        def assert_colors(*expected):
            for color, wanted in zip(colors(), expected):
                for a, b in zip(color, wanted):
                    self.assertAlmostEqual(a, b, delta=3)

        black = (0, 0, 0)
        self.game.player = 1
        shoot()
        assert_colors(ships[0].color, black)
        end_shot()
        assert_colors(faded(ships[0]), black)
        shoot()
        assert_colors(faded(ships[0]), ships[1].color)
        end_shot()
        assert_colors(ships[0].color, faded(ships[1]))
        ships[0].change_angle(20)
        shoot()
        assert_colors(faded(ships[0]), faded(ships[1]))
        end_shot()
        assert_colors(faded(ships[0]), ships[1].color)
        self.game.round_init()
        self.set_planets()
        self.game.view.show_round = 0
        self.place_ship(1, 300), self.place_ship(2, 300)
        self.game.player = 0
        self.game.draw()
        assert_colors((0, 0, 0), (0, 0, 0))

    def test_winning_path_stays_bright(self):
        self.game.view.background.fill((0, 0, 0))
        self.fire_at_opponent()
        self.assertEqual(self.game.view.trails.shown.get_at((200, 300))[:3], self.game.players[1].color)

    def test_camera_stands_still_while_paused(self):
        self.start()
        self.game.view.camera.zoom = 2
        self.game.menus.escape()
        self.step(5)
        self.assertEqual(self.game.view.camera.zoom, 2)

    def test_new_round_starts_without_zoom(self):
        self.game.view.camera.zoom = 2
        self.game.round_init()
        self.assertEqual(self.game.view.camera.zoom, 1)

    def test_bounce_halves_particles(self):
        self.Settings.BOUNCE = True
        self.game.create_particlesystem((400, 300), 5, 10)
        self.assertEqual(len(self.game.particlesystem), 2)

    def test_black_holes(self):
        self.Settings.MAX_PLANETS, self.Settings.MAX_BLACKHOLES = 0, 3
        self.game.round_init()
        self.assertTrue(all(p.type == "Blackhole" for p in self.game.planetsprites))
        self.step()

    def test_opens_fullscreen_by_default(self):
        self.assertTrue(self.game.preferences.fullscreen)
        self.assertTrue(pygame.display.get_surface().get_flags() & pygame.FULLSCREEN)

    def test_windowed_choice_is_remembered(self):
        self.choose(self.game.menus.settings, "Fullscreen")
        self.game.preferences.save()
        game = self.new_game(self.DESKTOP)
        self.assertFalse(game.preferences.fullscreen)
        self.assertFalse(pygame.display.get_surface().get_flags() & pygame.FULLSCREEN)

    def test_run_handles_keys_and_quits(self):
        self.start()
        self.game.player = 1
        self.press(keydown(pygame.K_UP), keydown(pygame.K_RIGHT))
        self.assertEqual(self.game.players[1].get_power(), 110)
        self.assertEqual(self.game.players[1].get_angle(), 92)

    def hit_player(self, victim, shooter, attempts=1):
        self.start()
        self.game.last = shooter
        self.game.player = 3 - shooter
        self.game.players[shooter].attempts = attempts
        self.game.players[victim].shot = True
        self.game.end_round(self.game.players[victim])

    def test_quick_hit_bonus(self):
        for attempts, bonus in ((1, 500), (2, 200), (3, 100), (4, 0)):
            with self.subTest(attempts=attempts):
                self.game.game_init()
                self.hit_player(victim=2, shooter=1, attempts=attempts)
                self.assertEqual(self.game.players[1].score, 1500 + bonus)

    def test_power_does_not_affect_the_score(self):
        self.game.players[1].change_power(200)
        with mock.patch.object(self.game.players[1], "init"):
            self.fire_at_opponent()
        self.assertEqual(self.game.players[1].get_power(), 300)
        self.assertEqual(self.game.players[1].score, 2000)

    def test_self_hit_costs_points(self):
        self.hit_player(victim=1, shooter=1)
        self.assertEqual(self.game.players[1].score, -2000)
        self.assertEqual(self.game.players[2].score, 0)

    def test_last_round_with_each_outcome(self):
        for victim, shooter in ((1, 2), (2, 1)):
            with self.subTest(victim=victim):
                self.game.preferences.max_rounds = 1
                self.game.game_init()
                self.hit_player(victim, shooter)
                self.assertTrue(self.game.game_over)
                self.step(150)

    def test_tied_game(self):
        self.game.preferences.max_rounds = 1
        self.game.game_init()
        self.game.players[1].add_score(-2000)
        self.hit_player(victim=2, shooter=1)
        self.assertEqual(self.game.players[1].score, self.game.players[2].score)
        self.assertTrue(self.game.game_over)

    def miss(self):
        """The current player fires, and the missile times out."""
        self.game.fire()
        self.game.missile.flight = 0
        self.game.missile.pos = (400, -200)
        self.step()

    def start_with_turns(self, max_turns, max_rounds=0):
        self.game.preferences.max_turns, self.game.preferences.max_rounds = max_turns, max_rounds
        self.game.game_init()
        self.start()

    def test_default_turn_limit(self):
        self.assertEqual(self.game.preferences.max_turns, 20)
        self.assertEqual(self.Settings.MAX_TURNS, 20)

    def test_round_without_a_hit_is_a_draw(self):
        for max_turns in (10, 20):
            with self.subTest(max_turns=max_turns):
                self.start_with_turns(max_turns)
                for _ in range(max_turns - 1):
                    self.miss()
                self.assertFalse(self.game.round_over)
                font = mock.Mock(wraps=self.Settings.font)
                with mock.patch.object(self.Settings, "font", font):
                    self.miss()
                self.assertTrue(self.game.round_over)
                self.assertFalse(self.game.game_over)
                self.assertIn("draw", " ".join(c.args[0] for c in font.render.call_args_list))
                self.assertEqual([p.score for p in self.game.players[1:]], [0, 0])
                self.step(10)
                self.game.fire()
                self.assertEqual(self.game.round, 2)
                self.assertFalse(self.game.round_over)
                self.miss()
                self.assertFalse(self.game.round_over)

    def status(self):
        """Return the texts that are drawn during play."""
        with mock.patch("slingshot.view.write") as write:
            self.game.draw()
        return [c.args[1] for c in write.call_args_list]

    def test_turn_is_shown(self):
        self.start_with_turns(10, max_rounds=3)
        self.assertIn("Round 1 of 3  ·  Turn 1 of 10", self.status())
        for _ in range(9):
            self.miss()
        self.assertIn("Round 1 of 3  ·  Turn 10 of 10", self.status())
        self.miss()
        self.assertIn("Round 1 of 3", self.status())
        self.game.fire()
        self.assertIn("Round 2 of 3  ·  Turn 1 of 10", self.status())

    def test_turn_is_not_shown_without_a_limit(self):
        self.start_with_turns(0)
        self.assertIn("Round 1", self.status())

    def test_no_turn_limit(self):
        self.start_with_turns(0)
        for _ in range(50):
            self.miss()
        self.assertFalse(self.game.round_over)

    def test_hit_on_the_last_turn_is_not_a_draw(self):
        self.start_with_turns(10)
        self.game.players[1].attempts, self.game.players[2].attempts = 4, 5
        with mock.patch.object(self.game.players[1], "init"), mock.patch.object(self.game.players[2], "init"):
            self.fire_at_opponent()
        self.assertEqual(self.game.players[1].score, 1500)

    def test_draw_in_the_last_round_ends_the_game(self):
        self.start_with_turns(10, max_rounds=1)
        for _ in range(10):
            self.miss()
        self.assertTrue(self.game.game_over)
        self.step(150)
        self.game.fire()
        self.assertEqual(self.game.round, 1)
        self.assertFalse(self.game.game_over)

    def test_ai_waits_after_a_draw(self):
        self.game.preferences.ai_player = 1
        self.start_with_turns(10)
        self.game.player = 1
        self.game.players[1].attempts, self.game.players[2].attempts = 4, 5
        self.miss()
        self.assertTrue(self.game.round_over)
        self.step(100)
        self.assertTrue(self.game.round_over)
        self.assertFalse(self.game.firing)

    def test_new_game_follows_last_round(self):
        self.game.preferences.max_rounds = 1
        self.game.game_init()
        self.fire_at_opponent()
        self.game.fire()
        self.assertEqual(self.game.round, 1)
        self.assertEqual(self.game.players[1].score, 0)
        self.assertFalse(self.game.game_over)

    def test_loser_starts_next_round(self):
        for loser in (1, 2):
            with self.subTest(loser=loser):
                self.game.game_init()
                self.game.players[3 - loser].add_score(100)
                self.game.round_init()
                self.assertEqual(self.game.player, loser)

    def test_offscreen_shot_times_out(self):
        self.start()
        self.set_planets()
        self.game.player = 1
        self.game.fire()
        self.game.missile.flight = 0
        self.game.missile.pos = (400, -200)
        self.step()
        self.assertFalse(self.game.firing)
        self.assertEqual(self.game.player, 2)

    def test_black_hole_swallows_shot_without_explosion(self):
        self.start()
        self.set_planets(self.blackhole((200, 300)))
        self.place_ship(1, 300)
        self.game.player = 1
        self.game.fire()
        self.game.missile.pos, self.game.missile.v = (190, 300), (0, 0)
        for _ in range(self.Settings.MAX_FLIGHT):
            self.step()
            if not self.game.firing:
                break
        self.assertEqual(self.game.player, 2)

    def test_cannot_fire_twice(self):
        self.start()
        self.game.player = 1
        self.game.fire()
        self.game.fire()
        self.assertEqual(self.game.players[1].attempts, 1)

    def test_particles_off(self):
        self.Settings.PARTICLES = False
        self.game.create_particlesystem((400, 300), 5, 10)
        self.assertEqual(len(self.game.particlesystem), 0)
        self.step()

    def test_big_particle_bursts_on_impact(self):
        self.set_planets(self.planet((400, 300), mass=0))
        self.game.create_particlesystem((410, 300), 1, 10)
        self.game.update_particles()
        sizes = {p.get_size() for p in self.game.particlesystem}
        self.assertEqual(sizes, {5})
        self.assertEqual(len(self.game.particlesystem), self.Settings.n_PARTICLES_5)

    def test_bounce_and_round_count_draw(self):
        self.game.preferences.bounce = True
        self.game.preferences.max_rounds = 3
        self.game.game_init()
        self.start()
        self.step(80)
        self.assertGreaterEqual(self.game.view.bounce_count, 125 - 7)
        self.assertLessEqual(self.game.view.bounce_count, 255)

    def test_random_style_varies_between_local_rounds(self):
        self.game.preferences.random = True
        self.game.game_init()
        styles = set()
        for _ in range(200):
            self.game.round_init()
            styles.add((self.Settings.BOUNCE, self.Settings.FIXED_POWER))
        self.assertEqual(len(styles), 4)

    def test_modifier_keys_scale_steps(self):
        cases = ((0, 10, 2), (pygame.KMOD_LCTRL, 1, 0.25), (pygame.KMOD_LSHIFT, 25, 5),
                 (pygame.KMOD_LALT, 0.2, 0.05), (pygame.KMOD_LCTRL | pygame.KMOD_NUM, 1, 0.25))
        player = self.game.players[1]
        for mod, power, angle in cases:
            with self.subTest(mod=mod):
                self.game.menus.current = None
                self.game.player = 1
                player.init()
                self.press(keydown(pygame.K_UP, mod), keydown(pygame.K_RIGHT, mod))
                self.assertAlmostEqual(player.get_power(), 100 + power)
                self.assertAlmostEqual(player.get_angle(), 90 + angle)
                self.press(keydown(pygame.K_DOWN, mod), keydown(pygame.K_LEFT, mod))
                self.assertAlmostEqual(player.get_power(), 100)
                self.assertAlmostEqual(player.get_angle(), 90)

    def test_space_and_return_fire(self):
        for key in (pygame.K_SPACE, pygame.K_RETURN):
            with self.subTest(key=key):
                self.game.game_init()
                self.game.menus.current = None
                self.game.player = 1
                self.press(keydown(key))
                self.assertEqual(self.game.players[1].attempts, 1)

    def test_aim_is_locked_after_round(self):
        self.fire_at_opponent()
        angle = self.game.players[1].get_angle()
        self.game.player = 1
        self.press(keydown(pygame.K_LEFT))
        self.assertEqual(self.game.players[1].get_angle(), angle)

    def test_real_event_queue(self):
        self.start()
        pygame.event.clear()
        pygame.event.post(keydown(pygame.K_ESCAPE))
        pygame.event.post(pygame.event.Event(pygame.QUIT))
        self.game.run()
        self.assertIs(self.game.menus.current, self.game.menus.pause)

    def test_quick_kill_is_not_announced_as_game_over(self):
        self.hit_player(victim=2, shooter=1)
        with mock.patch.object(self.game.view, "draw_banner") as banner:
            self.game.draw()
        banner.assert_called_once_with("Round 1", 25)

    def test_banner_disappears(self):
        self.start()
        with mock.patch.object(self.game.view, "draw_banner") as banner:
            for show_round, game_over, shown in ((31, False, True), (30, False, False), (31, True, False)):
                with self.subTest(show_round=show_round, game_over=game_over):
                    banner.reset_mock()
                    self.game.view.show_round, self.game.game_over = show_round, game_over
                    self.game.draw()
                    self.assertEqual(banner.called, shown)

    def test_prompt_after_round(self):
        for rounds, prompt in ((1, "new game"), (0, "new round")):
            with self.subTest(prompt=prompt):
                self.game.preferences.max_rounds = rounds
                self.game.game_init()
                self.game.round = rounds or 12
                font = mock.Mock(wraps=self.Settings.font)
                with mock.patch.object(self.Settings, "font", font):
                    self.hit_player(victim=2, shooter=1)
                self.assertIn(prompt, " ".join(c.args[0] for c in font.render.call_args_list))

    def test_main_creates_settings_dir_and_log(self):
        for path in SETTINGS_DIR.iterdir():
            path.unlink()
        SETTINGS_DIR.rmdir()
        with mock.patch.object(self.main.Game, "run", lambda game: print("ran")), \
                mock.patch("sys.stdout"), mock.patch("sys.stderr"):
            self.main.main()
            self.main.sys.stdout.close()
        self.assertEqual((SETTINGS_DIR / "logfile.txt").read_text(), "ran\n")

    def test_script_starts_the_game(self):
        with mock.patch.object(self.main, "main") as main:
            runpy.run_path(str(SCRIPT), run_name="__main__")
        main.assert_called_once_with()

    def test_save_creates_missing_dir(self):
        for path in SETTINGS_DIR.iterdir():
            path.unlink()
        SETTINGS_DIR.rmdir()
        self.game.preferences.save()
        self.assertTrue((SETTINGS_DIR / "settings").exists())

    def test_every_setting_survives_restart(self):
        flags = ("bounce", "fixed_power", "random", "fullscreen")
        for value in (True, False):
            with self.subTest(value=value):
                for flag in flags:
                    setattr(self.game.preferences, flag, value)
                self.Settings.PARTICLES = self.Settings.SOUND = value
                self.game.preferences.max_planets, self.game.preferences.max_blackholes = 7, 2
                self.game.preferences.ai_player = 3
                self.game.preferences.max_turns = 10
                self.game.preferences.timeout, self.game.preferences.max_rounds = 1000, 12
                self.game.preferences.save()
                self.Settings.PARTICLES = self.Settings.SOUND = True
                game = self.new_game(self.DESKTOP)
                self.assertEqual([getattr(game.preferences, f) for f in flags], [value] * len(flags))
                self.assertEqual((self.Settings.PARTICLES, self.Settings.SOUND), (value, value))
                prefs = game.preferences
                self.assertEqual((prefs.max_planets, prefs.max_blackholes, prefs.timeout, prefs.max_rounds,
                                  prefs.ai_player, prefs.max_turns), (7, 2, 1000, 12, 3, 10))

    def test_unreadable_settings_are_ignored(self):
        for text in ("", "nonsense", "Rounds: many\n", "Rounds: 1: 2\n", "\0\n"):
            with self.subTest(text=text):
                (SETTINGS_DIR / "settings").write_text(text + "\nMax_Planets: 7\n")
                preferences = self.new_game(self.DESKTOP).preferences
                self.assertEqual((preferences.max_rounds, preferences.max_planets), (0, 7))


if __name__ == "__main__":
    unittest.main()
