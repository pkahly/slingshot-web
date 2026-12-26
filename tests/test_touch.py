import math
import unittest
from unittest import mock

from support import GameTestCase, keydown

import pygame

from slingshot.display import px
from slingshot.menu import ACCENT, BUTTON


class TouchTest(GameTestCase):
    DESKTOP = (960, 540)

    def setUp(self):
        super().setUp()
        self.Settings.TOUCH = True
        self.game = self.new_game(self.DESKTOP)
        self.start()
        self.set_planets()
        self.place_ship(1, 300)
        self.place_ship(2, 300)
        self.game.player = 1
        self.ship = self.game.players[1]

    def names(self):
        return {button.name for button in self.game.controls.available()}

    def finger(self, kind, name=None, pos=(400, 300), finger=1):
        """Send a finger event at a button, or at a position in units."""
        if name:
            pos = self.game.controls.button(name).rect.center
        x, y = (n / size for n, size in zip(self.to_window(pos), pygame.display.get_surface().get_size()))
        self.game.events.handle(pygame.event.Event(kind, finger_id=finger, x=x, y=y))

    def down(self, name, finger=1):
        self.finger(pygame.FINGERDOWN, name, finger=finger)

    def up(self, finger=1):
        self.finger(pygame.FINGERUP, finger=finger)

    def tap(self, name):
        self.down(name)
        self.up()

    def aim(self):
        return self.ship.get_angle(), self.ship.get_power()

    def test_longest_status_fits_between_the_buttons(self):
        for desktop in ((800, 600), (1300, 600)):
            with self.subTest(desktop=desktop):
                self.game = self.new_game(desktop)
                self.start()
                self.Settings.MAX_ROUNDS = self.game.round = 100
                self.game.players[1].attempts = 19
                with mock.patch("slingshot.view.write") as write:
                    self.game.draw()
                text, position = next((c.args[1], c.kwargs) for c in write.call_args_list if "Turn" in c.args[1])
                self.assertEqual(text, "Round 100 of 100  ·  Turn 20 of 20")
                rect = pygame.Rect((0, 0), self.Settings.font.size(text))
                rect.midbottom = px(*position["midbottom"])
                for button in self.game.controls.available():
                    self.assertFalse(rect.colliderect((px(*button.rect.topleft), px(*button.rect.size))), button.name)

    def test_taps_match_the_arrow_keys(self):
        for name, key in (("left", pygame.K_LEFT), ("right", pygame.K_RIGHT),
                          ("less", pygame.K_DOWN), ("more", pygame.K_UP)):
            with self.subTest(button=name):
                self.ship.init()
                self.game.events.handle(keydown(key))
                self.game.events.handle(pygame.event.Event(pygame.KEYUP, key=key))
                expected = self.aim()
                self.ship.init()
                self.assertNotEqual(self.aim(), expected)
                self.tap(name)
                self.step(30)
                self.assertEqual(self.aim(), expected)

    def test_holding_repeats_the_same_step_like_a_key(self):
        before = self.ship.get_angle()
        self.down("right")
        delay = math.ceil(self.Settings.KEY_DELAY * self.Settings.FPS / 1000)
        self.step(delay - 1)
        self.assertEqual(self.ship.get_angle(), before + 2)
        for n in range(2, 12):
            self.step()
            self.assertEqual(self.ship.get_angle(), before + 2 * n)
        self.up()
        self.step(20)
        self.assertEqual(self.ship.get_angle(), before + 22)

    def test_power_stops_at_the_limits(self):
        for name, limit in (("more", self.Settings.MAXPOWER), ("less", 0)):
            with self.subTest(button=name):
                self.down(name)
                self.step(90)
                self.up()
                self.assertEqual(self.ship.get_power(), limit)
                self.tap(name)
                self.assertEqual(self.ship.get_power(), limit)

    def test_two_fingers_at_once(self):
        self.down("right", finger=1)
        self.down("more", finger=2)
        self.step(15)
        self.up(finger=1)
        angle, power = self.ship.get_angle(), self.ship.get_power()
        self.assertGreater(angle, 92)
        self.assertGreater(power, 110)
        self.step(5)
        self.assertEqual(self.ship.get_angle(), angle)
        self.assertGreater(self.ship.get_power(), power)

    def test_fire(self):
        self.tap("fire")
        self.assertTrue(self.game.firing)
        self.assertEqual(self.ship.attempts, 1)

    def test_taps_elsewhere_do_nothing(self):
        before = self.ship.get_angle(), self.ship.get_power()
        self.finger(pygame.FINGERDOWN, pos=(400, 300))
        self.step(20)
        self.assertFalse(self.game.firing)
        self.assertEqual((self.ship.get_angle(), self.ship.get_power()), before)

    def test_tapping_anywhere_after_a_round_starts_the_next(self):
        left_button = self.game.controls.button("left").rect.center
        for pos in ((400, 300), (5, 5), left_button, self.game.controls.button("fire").rect.center):
            with self.subTest(pos=pos):
                self.fire_at_opponent()
                number = self.game.round
                self.finger(pygame.FINGERDOWN, pos=pos)
                self.up()
                self.assertFalse(self.game.round_over)
                self.assertFalse(self.game.firing)
                self.assertEqual(self.game.round, number + 1)

    def test_tapping_anywhere_after_the_last_round_starts_a_new_game(self):
        self.Settings.MAX_ROUNDS = self.game.round
        self.fire_at_opponent()
        self.assertTrue(self.game.game_over)
        self.finger(pygame.FINGERDOWN, pos=(400, 300))
        self.assertFalse(self.game.game_over)
        self.assertEqual(self.game.round, 1)

    def test_pause_after_a_round_only_opens_the_menu(self):
        self.fire_at_opponent()
        self.tap("pause")
        self.assertIs(self.game.menus.current, self.game.menus.pause)
        self.assertTrue(self.game.round_over)

    def test_pause_stops_held_buttons(self):
        self.down("right", finger=1)
        self.down("pause", finger=2)
        self.assertIs(self.game.menus.current, self.game.menus.pause)
        before = self.ship.get_angle()
        self.game.menus.escape()
        self.step(30)
        self.assertEqual(self.ship.get_angle(), before)

    def test_held_buttons_do_not_carry_over_to_the_next_turn(self):
        self.down("right", finger=1)
        self.down("fire", finger=2)
        self.step(2)
        self.game.end_shot()
        self.game.firing = 0
        before = self.game.players[2].get_angle()
        self.step(30)
        self.assertEqual(self.game.players[2].get_angle(), before)

    def test_only_useful_buttons_are_shown(self):
        aim = {"left", "right", "less", "more"}
        self.assertEqual(self.names(), aim | {"fire", "pause"})
        self.Settings.FIXED_POWER = True
        self.assertEqual(self.names(), {"left", "right", "fire", "pause"})
        self.Settings.FIXED_POWER = False
        self.Settings.AI_PLAYER, self.game.player = 1, 2
        self.assertEqual(self.names(), {"pause"})
        self.Settings.AI_PLAYER, self.game.player = 0, 1
        self.game.fire()
        self.assertEqual(self.names(), {"pause"})
        self.game.firing, self.game.round_over = 0, True
        self.assertEqual(self.names(), {"fire", "pause"})

    def test_a_mouse_works_too(self):
        def click(kind, name, **extra):
            pos = self.to_window(self.game.controls.button(name).rect.center)
            self.game.events.handle(pygame.event.Event(kind, pos=pos, button=1, **extra))
        click(pygame.MOUSEBUTTONDOWN, "more")
        click(pygame.MOUSEBUTTONUP, "more")
        self.step(30)
        self.assertEqual(self.ship.get_power(), 110)
        # The mouse event that accompanies a touch must not count twice.
        click(pygame.MOUSEBUTTONDOWN, "more", touch=True)
        self.assertEqual(self.ship.get_power(), 110)

    def test_buttons_fit_and_stay_clear_of_each_other(self):
        for size in ((800, 600), (960, 540), (1170, 540)):
            with self.subTest(size=size):
                self.game = self.new_game(size)
                field = pygame.Rect(0, 0, self.Settings.WIDTH, self.Settings.HEIGHT)
                rects = [button.rect for button in self.game.controls.buttons]
                for i, rect in enumerate(rects):
                    self.assertTrue(field.contains(rect))
                    self.assertGreaterEqual(min(rect.size), 60)
                    self.assertEqual(rect.collidelist(rects[i + 1:]), -1)

    def test_buttons_are_drawn_only_with_touch(self):
        with mock.patch.object(self.game.controls, "draw") as draw:
            self.game.draw()
            draw.assert_called_once()
            self.Settings.TOUCH = False
            self.game.draw()
            draw.assert_called_once()

    def test_every_button_has_a_centered_symbol(self):
        for button in self.game.controls.buttons:
            with self.subTest(button=button.name):
                target = pygame.Surface(self.game.view.screen.get_size())
                button.draw_symbol(target, (255, 255, 255))
                parts = pygame.mask.from_threshold(target, (255, 255, 255), (60, 60, 60)).get_bounding_rects()
                self.assertTrue(parts)
                drawn, area = parts[0].unionall(parts), pygame.Rect(px(*button.rect.topleft), px(*button.rect.size))
                self.assertTrue(area.contains(drawn))
                self.assertLess(math.dist(drawn.center, area.center), px(5))
                if button.name != "fire":
                    image = target.subsurface(drawn)
                    symbol, upside_down = (pygame.mask.from_threshold(im, (255, 255, 255), (60, 60, 60))
                                           for im in (image, pygame.transform.flip(image, False, True)))
                    self.assertGreater(symbol.overlap_area(upside_down, (0, 0)), 0.9 * symbol.count())

    def test_a_held_button_is_highlighted(self):
        for held, color in ((False, BUTTON), (True, ACCENT)):
            with self.subTest(held=held):
                button = self.game.controls.button("left")
                target = pygame.Surface(self.game.view.screen.get_size(), pygame.SRCALPHA)
                button.draw(target, held)
                self.assertEqual(target.get_at(px(button.rect.left + 12, button.rect.centery))[:3], color[:3])

    def test_no_touch_controls_on_the_desktop(self):
        self.Settings.TOUCH = False
        self.down("fire")
        self.assertFalse(self.game.firing)

    def test_menus_suit_a_phone(self):
        self.assertNotIn("Esc", str(self.game.menus.help.body))
        self.assertIn("Tap", str(self.game.menus.help.body))

    def test_prompt_after_round(self):
        font = mock.Mock(wraps=self.Settings.font)
        with mock.patch.object(self.Settings, "font", font):
            self.fire_at_opponent()
        texts = " ".join(c.args[0] for c in font.render.call_args_list)
        self.assertIn("Tap anywhere for a new round", texts)


if __name__ == "__main__":
    unittest.main()
