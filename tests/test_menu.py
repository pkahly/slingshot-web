import unittest
from unittest import mock

from support import SETTINGS_DIR, GameTestCase, keydown

import pygame

UP, DOWN, LEFT, RIGHT, ENTER, SPACE, ESCAPE = (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT,
                                               pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE)


class MenuTest(GameTestCase):
    def setUp(self):
        super().setUp()
        m = self.game.menus
        self.menus = (m.title, m.pause, m.settings, m.confirm, m.help, m.about)

    def keys(self, *keys):
        self.press(*map(keydown, keys))

    def labels(self, menu):
        return [row.label for row in menu.rows]

    def rect(self, label):
        menu = self.game.menus.current
        return menu.layout()[self.labels(menu).index(label)]

    def mouse(self, kind, units):
        """Send a mouse event at a position in playfield units."""
        extra = {"button": 1} if kind == pygame.MOUSEBUTTONDOWN else {}
        self.press(pygame.event.Event(kind, pos=self.to_window(units), **extra))

    def click(self, label):
        self.mouse(pygame.MOUSEBUTTONDOWN, self.rect(label).center)

    def test_every_menu_fits_and_draws(self):
        for desktop in ((800, 600), (1920, 1080)):
            self.game = self.new_game(desktop)
            for name in ("title", "pause", "settings", "confirm", "help", "about"):
                with self.subTest(desktop=desktop, menu=name):
                    self.game.menus.current = getattr(self.game.menus, name)
                    before = self.game.view.screen.copy()
                    self.game.draw()
                    self.assertNotEqual(pygame.image.tobytes(before, "RGB"),
                                        pygame.image.tobytes(self.game.view.screen, "RGB"))
                    field = pygame.Rect(0, 0, self.Settings.WIDTH, self.Settings.HEIGHT)
                    self.assertTrue(field.contains(self.game.menus.current.rect()))
                    rects = self.game.menus.current.layout()
                    for rect in rects:
                        self.assertTrue(self.game.menus.current.rect().contains(rect))
                    for a, b in zip(rects, rects[1:]):
                        self.assertLessEqual(a.bottom, b.top)

    def test_text_fits_its_menu(self):
        from slingshot.display import px
        for menu in self.menus:
            for line in menu.body:
                if isinstance(line, str):
                    self.assertLessEqual(self.Settings.font.size(line)[0], px(menu.width - 2 * menu.PADDING), line)
            for row in menu.rows:
                self.assertLessEqual(self.Settings.hint_font.size(row.hint)[0], px(menu.width - 2 * menu.PADDING), row.hint)

    def test_title_starts_a_game(self):
        self.assertIs(self.game.menus.current, self.game.menus.title)
        self.game.preferences.max_planets = 7
        self.keys(ENTER)
        self.assertIsNone(self.game.menus.current)
        self.assertTrue(self.game.started)
        self.assertEqual(self.Settings.MAX_PLANETS, 7)

    def test_escape_on_title_does_nothing(self):
        self.keys(ESCAPE)
        self.assertIs(self.game.menus.current, self.game.menus.title)

    def test_escape_pauses_and_resumes(self):
        self.start()
        self.keys(ESCAPE)
        self.assertIs(self.game.menus.current, self.game.menus.pause)
        self.keys(ESCAPE)
        self.assertIsNone(self.game.menus.current)

    def test_pause_freezes_the_shot(self):
        self.start()
        self.set_planets()
        self.game.player = 1
        self.game.fire()
        self.step(3)
        self.game.menus.escape()
        pos = self.game.missile.pos
        self.step(10)
        self.assertEqual(self.game.missile.pos, pos)
        self.game.menus.escape()
        self.step()
        self.assertNotEqual(self.game.missile.pos, pos)

    def test_back_returns_to_where_the_menu_was_opened(self):
        for source in (self.game.menus.title, self.game.menus.pause):
            for item, target in (("Settings", self.game.menus.settings), ("How to play", self.game.menus.help),
                                 ("About", self.game.menus.about)):
                for leave in (lambda: self.keys(ESCAPE), lambda: self.click("Back")):
                    with self.subTest(source=source.title, item=item):
                        self.game.menus.current = source
                        self.choose(source, item)
                        self.assertIs(self.game.menus.current, target)
                        leave()
                        self.assertIs(self.game.menus.current, source)
                        self.assertEqual(source.rows[source.focus].label, item)

    def test_quit(self):
        for menu in (self.game.menus.title, self.game.menus.pause):
            self.game.q = False
            self.choose(menu, "Quit")
            self.assertTrue(self.game.q)

    def test_focus_skips_headings_and_disabled_rows_and_wraps(self):
        menu = self.game.menus.settings
        self.game.menus.current = None
        self.game.menus.open(menu)
        enabled = [i for i, row in enumerate(menu.rows) if row.enabled()]
        self.assertEqual(menu.focus, enabled[0])
        self.keys(UP)
        self.assertEqual(menu.focus, enabled[-1])
        self.keys(DOWN)
        for i in enabled[1:]:
            self.keys(DOWN)
            self.assertEqual(menu.focus, i)

    def test_stepper_changes_and_clamps(self):
        for label, attr, low, high in (("AI opponent", "ai_player", 0, 3), ("Rounds", "max_rounds", 0, 100),
                                       ("Max turns", "max_turns", 0, 20),
                                       ("Max Planets", "max_planets", 0, 8),
                                       ("Max Black Holes", "max_blackholes", 0, 3), ("Shot timeout", "timeout", 500, 2000)):
            with self.subTest(label=label):
                self.game.menus.current = self.game.menus.settings
                self.focus(label)
                self.keys(*[RIGHT] * 101)
                self.assertEqual(getattr(self.game.preferences, attr), high)
                self.keys(*[LEFT] * 101)
                self.assertEqual(getattr(self.game.preferences, attr), low)

    def test_stepper_arrows_are_clickable(self):
        self.game.menus.current = self.game.menus.settings
        rect = self.rect("Max Planets")
        row = self.focus("Max Planets")
        less, more = row.arrows(rect)
        self.mouse(pygame.MOUSEBUTTONDOWN, more.center)
        self.assertEqual(self.game.preferences.max_planets, 5)
        self.mouse(pygame.MOUSEBUTTONDOWN, less.center)
        self.mouse(pygame.MOUSEBUTTONDOWN, less.center)
        self.assertEqual(self.game.preferences.max_planets, 3)
        self.mouse(pygame.MOUSEBUTTONDOWN, (rect.left + 20, rect.centery))
        self.assertEqual(self.game.preferences.max_planets, 3)

    def test_infinite_rounds_are_named(self):
        self.game.menus.current = self.game.menus.settings
        self.assertEqual(self.focus("Rounds").text(), "Unlimited")
        self.keys(RIGHT)
        self.assertEqual(self.focus("Rounds").text(), "1")

    def test_turn_limits(self):
        self.game.menus.current = self.game.menus.settings
        row, names = self.focus("Max turns"), []
        for _ in range(3):
            names.append(row.text())
            self.keys(LEFT)
        self.assertEqual(names, ["20", "10", "No limit"])

    def test_ai_levels_are_named(self):
        self.game.menus.current = self.game.menus.settings
        row, names = self.focus("AI opponent"), []
        for _ in range(4):
            names.append(row.text())
            self.keys(RIGHT)
        self.assertEqual(names, ["Off", "Easy", "Medium", "Hard"])

    def test_toggles(self):
        for label, owner, attr in (("Fixed power", self.game.preferences, "fixed_power"),
                                   ("Bouncing walls", self.game.preferences, "bounce"),
                                   ("Fullscreen", self.game.preferences, "fullscreen"),
                                   ("Particles", self.Settings, "PARTICLES"),
                                   ("Sound effects", self.Settings, "SOUND")):
            with self.subTest(label=label):
                self.game.menus.current = self.game.menus.settings
                self.focus(label)
                before = getattr(owner, attr)
                for key in (ENTER, SPACE):
                    self.keys(key)
                    before = not before
                    self.assertEqual(getattr(owner, attr), before)
                self.keys(RIGHT)
                self.assertTrue(getattr(owner, attr))
                self.keys(LEFT)
                self.assertFalse(getattr(owner, attr))
                self.click(label)
                self.assertTrue(getattr(owner, attr))
                self.assertIs(self.game.menus.current, self.game.menus.settings)

    def test_changes_are_saved_immediately(self):
        self.game.menus.current = self.game.menus.settings
        for label, line in (("Rounds", "Rounds: 1"), ("Bouncing walls", "Bounce: 1"), ("Sound effects", "Sound: 0")):
            with self.subTest(label=label):
                self.focus(label)
                self.game.events.handle(keydown(LEFT if line.endswith("0") else RIGHT))
                self.assertIn(line, (SETTINGS_DIR / "settings").read_text().splitlines())
        pos = self.to_window(self.rect("Particles").center)
        self.game.events.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1))
        self.assertIn("Particles: 0", (SETTINGS_DIR / "settings").read_text().splitlines())

    def test_only_changes_are_saved(self):
        with mock.patch.object(self.game.preferences, "save") as save:
            self.keys(DOWN, UP, ENTER, SPACE)
        save.assert_not_called()

    def test_fullscreen_applies_immediately(self):
        with mock.patch("pygame.display.set_mode", wraps=pygame.display.set_mode) as set_mode:
            self.choose(self.game.menus.settings, "Fullscreen")
            self.assertFalse(set_mode.call_args.args[1] & pygame.FULLSCREEN)
            self.choose(self.game.menus.settings, "Fullscreen")
            self.assertTrue(set_mode.call_args.args[1] & pygame.FULLSCREEN)

    def test_toggle_shows_its_state(self):
        from slingshot.menu import ACCENT, TEXT, TRACK, Toggle
        rect = pygame.Rect(100, 100, 300, 32)
        toggle = Toggle("Label", self.game.preferences, "bounce")
        for on, track, knob_x in ((True, ACCENT, 378), (False, TRACK, 360)):
            with self.subTest(on=on):
                self.game.preferences.bounce = on
                target = pygame.Surface(self.DESKTOP)
                toggle.draw(target, rect, False)
                self.assertEqual(target.get_at((369, rect.centery))[:3], track)
                self.assertEqual(target.get_at((knob_x, rect.centery))[:3], TEXT)

    def test_settings_without_effect_are_disabled(self):
        self.assertTrue(self.row("Fixed power").enabled())
        self.game.preferences.random = True
        for label in ("Fixed power", "Bouncing walls"):
            self.assertFalse(self.row(label).enabled())
        self.game.preferences.max_blackholes = 1
        self.assertTrue(self.row("Max Planets").enabled())

    def test_disabled_rows_ignore_the_mouse(self):
        self.game.preferences.random = True
        self.game.menus.current = self.game.menus.settings
        focus = self.game.menus.current.focus
        self.click("Fixed power")
        self.assertFalse(self.game.preferences.fixed_power)
        self.assertEqual(self.game.menus.current.focus, focus)

    def test_hover_moves_focus(self):
        self.mouse(pygame.MOUSEMOTION, self.rect("Settings").center)
        menu = self.game.menus.current
        self.assertEqual(menu.rows[menu.focus].label, "Settings")
        self.mouse(pygame.MOUSEMOTION, (1, 1))
        self.assertEqual(menu.rows[menu.focus].label, "Settings")

    def test_mouse_works_in_scaled_and_letterboxed_windows(self):
        self.game = self.new_game((1920, 1080))
        for size in ((1000, 700), (600, 700)):
            with self.subTest(size=size):
                pygame.display.set_mode(size, pygame.RESIZABLE)
                self.game.menus.current = self.game.menus.title
                self.click("Settings")
                self.assertIs(self.game.menus.current, self.game.menus.settings)

    def test_other_buttons_and_clicks_in_play_do_nothing(self):
        pos = self.rect("Settings").center
        self.press(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=3))
        self.assertIs(self.game.menus.current, self.game.menus.title)
        self.start()
        self.mouse(pygame.MOUSEBUTTONDOWN, pos)
        self.mouse(pygame.MOUSEMOTION, pos)
        self.assertIsNone(self.game.menus.current)

    def test_cursor_is_only_visible_in_menus(self):
        with mock.patch("pygame.mouse.set_visible") as visible:
            self.game.draw()
            visible.assert_called_with(True)
            self.start()
            visible.assert_called_with(False)

    def test_held_confirm_key_does_not_fire(self):
        self.press(keydown(ENTER), keydown(ENTER), release=False)
        self.assertIsNone(self.game.menus.current)
        self.assertFalse(self.game.firing)
        self.press(pygame.event.Event(pygame.KEYUP, key=ENTER))
        self.keys(ENTER)
        self.assertTrue(self.game.firing)

    def test_new_game_asks_while_playing(self):
        self.start()
        self.game.players[1].add_score(100)
        self.game.menus.escape()
        self.choose(self.game.menus.pause, "New game")
        self.assertIs(self.game.menus.current, self.game.menus.confirm)
        self.click("Cancel")
        self.assertIs(self.game.menus.current, self.game.menus.pause)
        self.assertEqual(self.game.players[1].score, 100)
        self.choose(self.game.menus.pause, "New game")
        self.click("Start new game")
        self.assertIsNone(self.game.menus.current)
        self.assertEqual(self.game.players[1].score, 0)

    def test_confirmation_mentions_changed_settings(self):
        self.start()
        for changed in (False, True):
            self.game.preferences.bounce = changed
            self.choose(self.game.menus.pause, "New game")
            self.assertEqual("settings" in " ".join(self.game.menus.confirm.body), changed)

    def test_changed_settings_can_be_applied(self):
        label = "Start game with these settings"
        self.assertFalse(self.row(label).enabled())
        changes = {"max_planets": 7, "max_blackholes": 2, "timeout": 1000, "max_rounds": 5, "max_turns": 10,
                   "ai_player": 1,
                   "bounce": True, "fixed_power": True, "random": True}
        for attr, value in changes.items():
            with self.subTest(setting=attr):
                original = getattr(self.game.preferences, attr)
                setattr(self.game.preferences, attr, value)
                self.assertTrue(self.row(label).enabled())
                setattr(self.game.preferences, attr, original)
        self.game.preferences.max_planets = 8
        self.choose(self.game.menus.settings, label)
        self.assertIsNone(self.game.menus.current)
        self.assertEqual(self.Settings.MAX_PLANETS, 8)

    def test_random_styles_are_not_changed_settings(self):
        self.game.preferences.random = True
        self.game.start()
        for style in (True, False):
            with self.subTest(style=style), mock.patch.object(self.main, "choice", return_value=style):
                self.Settings.MAX_PLANETS = 0
                self.game.round_init()
                self.assertEqual(self.Settings.BOUNCE, style)
                self.assertFalse(self.game.preferences.changed())
        self.game.preferences.random = False
        self.assertTrue(self.game.preferences.changed())

    def test_game_status_is_hidden_behind_menus(self):
        self.start()
        with mock.patch.object(self.game.view, "draw_status") as status:
            self.game.draw()
            status.assert_called_once_with(self.game)
            self.game.menus.escape()
            self.game.draw()
            status.assert_called_once_with(self.game)

    def test_only_menus_with_hints_reserve_space_for_them(self):
        for menu in self.menus:
            gap = menu.rect().bottom - menu.layout()[-1].bottom
            self.assertEqual(gap > menu.PADDING, any(row.hint for row in menu.rows), menu.title)

    def test_about_shows_the_license(self):
        text = " ".join(self.game.menus.about.body)
        for part in ("Jonathan Musther", "Bart Mak", "Marcus Dreier", "Ryan Kavanagh", "GNU General Public License",
                     "WITHOUT ANY WARRANTY"):
            self.assertIn(part, text)

    def row(self, label, menu=None):
        menu = menu or self.game.menus.settings
        return menu.rows[self.labels(menu).index(label)]

    def focus(self, label):
        menu = self.game.menus.current
        menu.focus = self.labels(menu).index(label)
        return menu.rows[menu.focus]


if __name__ == "__main__":
    unittest.main()
