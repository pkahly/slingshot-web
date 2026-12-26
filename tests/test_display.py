import unittest
from unittest import mock

from support import GameTestCase

import pygame


class DisplayTest(GameTestCase):
    def lit_rect(self, surface):
        return pygame.mask.from_threshold(surface, (255, 255, 255), (60, 60, 60)).get_bounding_rects()

    def spy_set_mode(self):
        """The dummy driver cannot provide every requested mode, so check the requests."""
        return mock.patch("pygame.display.set_mode", wraps=pygame.display.set_mode)

    def test_frame_has_native_resolution(self):
        for desktop in ((1920, 1080), (2560, 1440), (1366, 768), (3440, 1440), (1024, 768)):
            with self.subTest(desktop=desktop), self.spy_set_mode() as set_mode:
                game = self.new_game(desktop)
                self.assertEqual(game.view.screen.get_size(), desktop)
                set_mode.assert_called_once_with(desktop, pygame.FULLSCREEN)

    def test_playfield_matches_screen_shape(self):
        for desktop, width, scale in (((1920, 1080), 1067, 1.8), ((800, 600), 800, 1), ((1600, 1200), 800, 2)):
            with self.subTest(desktop=desktop):
                self.new_game(desktop)
                self.assertEqual((self.Settings.WIDTH, self.Settings.HEIGHT), (width, 600))
                self.assertAlmostEqual(self.Settings.SCALE, scale)

    def test_narrow_screen_keeps_whole_playfield(self):
        with self.spy_set_mode() as set_mode:
            game = self.new_game((1080, 1920))
        self.assertEqual(self.Settings.WIDTH, 800)
        self.assertEqual(game.view.screen.get_size(), (1080, 810))
        set_mode.assert_called_once_with((1080, 1920), pygame.FULLSCREEN)

    def test_window_is_resizable_and_smaller_than_desktop(self):
        self.game = self.new_game((1920, 1080))
        with self.spy_set_mode() as set_mode:
            self.choose(self.game.menus.settings, "Fullscreen")
        set_mode.assert_called_once_with((1440, 810), pygame.RESIZABLE)

    def test_present_fits_and_centers_frame(self):
        from slingshot.display import present
        frame = pygame.Surface((1920, 1080))
        frame.fill((255, 255, 255))
        for window, expected in (((960, 540), (0, 0, 960, 540)), ((960, 740), (0, 100, 960, 540)),
                                 ((1160, 540), (100, 0, 960, 540)), ((1920, 1080), (0, 0, 1920, 1080))):
            with self.subTest(window=window):
                target = pygame.Surface(window)
                target.fill((255, 0, 0))
                present(frame, target)
                self.assertEqual(self.lit_rect(target), [pygame.Rect(expected)])
                if window == (960, 740):
                    self.assertEqual(target.get_at((0, 0))[:3], (0, 0, 0))

    def test_landscape_frame_has_the_shape_of_the_screen_held_sideways(self):
        from slingshot.display import landscape_frame
        for screen in ((640, 360), (360, 640), (915, 412), (412, 915), (1024, 768)):
            with self.subTest(screen=screen):
                width, height = landscape_frame(screen, 960 * 540)
                self.assertAlmostEqual(width / height, max(screen) / min(screen), delta=0.01)
                self.assertAlmostEqual(width * height, 960 * 540, delta=2000)

    def test_images_and_text_grow_with_the_screen(self):
        sizes = []
        for desktop in ((800, 600), (1600, 1200)):
            game = self.new_game(desktop)
            sizes.append((game.players[1].image.get_width(), game.missile.image.get_width(),
                          game.view.background.get_width(), self.Settings.font.get_height()))
        for small, large in zip(*sizes):
            self.assertAlmostEqual(large, 2 * small, delta=2)

    def test_planet_image_grows_but_its_radius_does_not(self):
        self.new_game((1600, 1200))
        for planet in self.new_game((1600, 1200)).planetsprites:
            self.assertAlmostEqual(planet.image.get_width(), 2 * 2 * planet.r / 0.96, delta=2)
            self.assertLessEqual(planet.r, 100)

    def test_sprites_are_drawn_at_scaled_positions(self):
        from slingshot.display import draw_sprites
        self.game = self.new_game((1920, 1080))
        ship = self.place_ship(2, 200)
        ship.image = pygame.Surface((10, 10))
        ship.image.fill((255, 255, 255))
        target = pygame.Surface((1920, 1080))
        draw_sprites(target, [ship])
        self.assertEqual(self.lit_rect(target)[0].center, (round(ship.rect.centerx * 1.8), 360))

    def test_second_ship_stands_at_the_right_edge(self):
        game = self.new_game((1920, 1080))
        self.assertEqual(game.players[1].rect.left, 20)
        self.assertEqual(game.players[2].rect.right, 1067 - 20)

    def test_planets_use_the_whole_width(self):
        self.game = self.new_game((1920, 1080))
        xs = []
        for _ in range(60):
            for p in self.game.create_planets():
                xs.append(p.pos[0])
                self.assertTrue(75 + p.r <= p.pos[0] + 1 and p.pos[0] - 1 <= 1067 - 75 - p.r)
        self.assertGreater(max(xs), 800)

    def test_bounce_and_visibility_follow_the_width(self):
        from slingshot.particle import Particle
        self.new_game((1920, 1080))
        self.Settings.BOUNCE = True
        p = Particle((900, 300))
        self.assertTrue(p.visible())
        p.pos, p.v = (1060, 300), (20, 0)
        p.update([])
        self.assertEqual(p.v, (-20, 0))
        self.assertEqual(p.pos[0], 1066)

    def test_hits_do_not_depend_on_resolution(self):
        shapes = []
        for desktop in ((800, 600), (1920, 1080), (3840, 2160)):
            self.game = self.new_game(desktop)
            ship = self.place_ship(1, 300)
            ship.change_angle(30)
            shapes.append([ship.hit((x, y)) for x in range(10, 75) for y in range(270, 330)])
        self.assertTrue(any(shapes[0]))
        self.assertEqual(shapes[0], shapes[1])
        self.assertEqual(shapes[0], shapes[2])

    def test_whole_round_plays_on_a_wide_screen(self):
        self.game = self.new_game((1920, 1080))
        self.fire_at_opponent()
        self.assertEqual(self.game.players[1].score, 2000)
        self.step(150)

    def test_zoomed_scene_shrinks_towards_the_center(self):
        self.game = self.new_game((1920, 1080))
        self.start()
        self.set_planets()
        self.game.view.show_round = 0
        self.game.view.camera.zoom = 2
        self.game.draw()
        # the frame of the playfield covers the middle half
        for pos in ((480, 540), (960, 270)):
            self.assertEqual(self.game.view.screen.get_at(pos)[:3], (150, 150, 150))

    def edge_colors(self, rect, depth):
        """Return the colors some pixels inside the middle of each edge."""
        inner = rect.inflate(-2 * depth, -2 * depth)
        points = (inner.midtop, inner.midleft, (inner.centerx, inner.bottom - 1), (inner.right - 1, inner.centery))
        return [self.game.view.screen.get_at(point)[:3] for point in points]

    def draw_walls(self, desktop, bounce, zoom):
        """Draw an empty playfield and return where it is on the screen."""
        self.game = self.new_game(desktop)
        self.start()
        self.set_planets()
        self.Settings.BOUNCE = bounce
        self.game.view.show_round = 0
        self.game.view.camera.zoom = zoom
        self.game.draw()
        screen = self.game.view.screen.get_rect()
        return screen.inflate(screen.w / zoom - screen.w, screen.h / zoom - screen.h)

    def test_bouncing_walls_have_a_thick_red_outline(self):
        for desktop in ((1059, 489), (1280, 720), (1920, 1080)):
            for zoom in (1, 2):
                with self.subTest(desktop=desktop, zoom=zoom):
                    field = self.draw_walls(desktop, True, zoom)
                    red = (self.game.view.bounce_count, 0, 0)
                    for depth in (1, round(3 * self.Settings.SCALE)):
                        self.assertEqual(self.edge_colors(field, depth), [red] * 4)

    def test_open_walls_have_no_red_outline(self):
        field = self.draw_walls((1280, 720), False, 1)
        self.assertNotIn((self.game.view.bounce_count, 0, 0), self.edge_colors(field, 0))

    def test_sprites_shrink_with_the_zoom(self):
        from slingshot.display import draw_sprites
        ship = self.place_ship(2, 200)
        ship.image = pygame.Surface((40, 40))
        ship.image.fill((255, 255, 255))
        target = pygame.Surface(self.DESKTOP)
        draw_sprites(target, [ship], 2)
        rect = self.lit_rect(target)[0]
        self.assertEqual((rect.size, rect.center), ((20, 20), (400 + (ship.rect.centerx - 400) // 2, 250)))

    def test_zoomed_sprites_keep_their_transparency(self):
        from slingshot.display import draw_sprites
        target = pygame.Surface(self.DESKTOP)
        target.fill((255, 255, 255))
        planet = self.planet()
        planet.image.set_alpha(0)
        draw_sprites(target, [planet, self.blackhole((100, 100))], 2)
        self.assertEqual(self.lit_rect(target), [target.get_rect()])
        self.assertEqual(pygame.mask.from_threshold(target, (255, 255, 255), (1, 1, 1)).count(), 800 * 600)

    def test_text_is_drawn_where_it_belongs(self):
        from slingshot.display import write
        for anchor in ("topleft", "midtop", "center", "midright"):
            with self.subTest(anchor=anchor):
                target = pygame.Surface(self.DESKTOP)
                write(target, "HHHH", self.Settings.heading_font, (255, 255, 255), **{anchor: (400, 300)})
                letters = self.lit_rect(target)
                self.assertEqual(len(letters), 4)
                drawn = letters[0].unionall(letters)
                expected = pygame.Rect((0, 0), self.Settings.heading_font.size("HHHH"))
                setattr(expected, anchor, (400, 300))
                self.assertTrue(expected.contains(drawn))
                self.assertGreater(drawn.width, expected.width * 0.8)

    def test_boxes_are_filled_and_have_a_border(self):
        from slingshot.display import rounded
        inside, border = (10, 20, 30, 255), (200, 100, 50, 255)
        box = rounded((100, 60), 10, inside, border)
        self.assertEqual(box.get_at((50, 30)), inside)
        self.assertEqual(box.get_at((50, 0)), border)
        self.assertEqual(box.get_at((0, 0)).a, 0)
        self.assertEqual(rounded((100, 60), 10, inside).get_at((50, 0)), inside)

    def test_lines_get_thicker_with_the_screen(self):
        from slingshot.display import draw_line
        for desktop, width in (((800, 600), 1), ((2400, 1800), 3)):
            with self.subTest(desktop=desktop):
                self.new_game(desktop)
                target = pygame.Surface(desktop)
                draw_line(target, (255, 255, 255), (100, 100), (200, 100))
                self.assertEqual(self.lit_rect(target)[0].height, width)


class CameraTest(GameTestCase):
    def setUp(self):
        super().setUp()
        from slingshot.display import Camera
        self.camera = Camera()

    def follow(self, *positions):
        zooms = []
        for pos in positions:
            self.camera.follow(pos)
            zooms.append(self.camera.zoom)
        return zooms

    def test_no_zoom_inside_the_playfield(self):
        self.assertEqual(self.follow((400, 300), (40, 100), (760, 500), (400, 20)), [1] * 4)

    def test_zooms_out_gradually_and_keeps_the_missile_in_view(self):
        from slingshot.display import project
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            with self.subTest(direction=(dx, dy)):
                self.camera.reset()
                last = 1
                for i in range(-10, 90):
                    pos = (400 + dx * (400 + 8 * i), 300 + dy * (300 + 6 * i))
                    zoom, = self.follow(pos)
                    self.assertGreaterEqual(zoom, last)
                    self.assertLess(zoom - last, 0.05)
                    x, y = project(pos, zoom)
                    self.assertTrue(0 <= x <= 800 and 0 <= y <= 600)
                    last = zoom
                self.assertGreater(last, 2)

    def flight(self, pos, v):
        """Fly straight until the missile leaves the game. Return (position, zoom) per tick."""
        from slingshot.particle import Particle
        self.camera.reset()
        missile = Particle(pos)
        missile.v = v
        result = []
        while missile.update([]):
            result.append((missile.pos, *self.follow(missile.pos)))
        return result

    def test_missile_never_flies_backwards_on_screen(self):
        from slingshot.display import project
        for v in ((0, -15), (15, 0), (20, -15), (20, -14), (-20, 16)):
            with self.subTest(v=v):
                path = [project(pos, zoom) for pos, zoom in self.flight((400, 300), v)]
                distances = [abs(x - 400) + abs(y - 300) for x, y in path]
                for a, b in zip(distances, distances[1:]):
                    self.assertGreater(b, a)

    def test_zoom_speed_changes_gradually_around_corners(self):
        for pos, v in (((62, 300), (20, -9)), ((500, 60), (18, -6)), ((400, 300), (20, -14))):
            with self.subTest(pos=pos, v=v):
                zooms = [zoom for _, zoom in self.flight(pos, v)]
                speeds = [b - a for a, b in zip(zooms, zooms[1:]) if a > 1]
                self.assertGreater(len(speeds), 20)
                for a, b in zip(speeds, speeds[1:]):
                    self.assertLess(abs(b - a), 0.012)

    def test_does_not_zoom_in_while_the_missile_is_outside(self):
        far, = self.follow((400, -300))
        self.assertEqual(set(self.follow(*[(400, -10)] * 200)), {far})

    def test_zooms_in_smoothly_after_a_lag(self):
        far, = self.follow((400, -300))
        lag = self.camera.LAG
        self.assertGreaterEqual(lag, self.Settings.FPS // 2)
        zooms = self.follow(*[(400, 100)] * (lag + 200))
        self.assertEqual(set(zooms[:lag]), {far})
        self.assertLess(zooms[lag], far)
        self.assertEqual(zooms[-1], 1)
        for a, b in zip(zooms, zooms[1:]):
            self.assertTrue(0 <= a - b < 0.1)

    def test_leaving_again_restarts_the_lag(self):
        far, = self.follow((400, -300))
        lag = self.camera.LAG
        inside = [(400, 100)] * (lag - 1)
        self.assertEqual(set(self.follow(*inside, (400, -10), *inside)), {far})

    def test_leaving_during_zoom_in_does_not_jump(self):
        self.follow((400, -300))
        zoom = self.follow(*[(400, 100)] * (self.camera.LAG + 10))[-1]
        self.assertGreater(zoom, 1.1)
        self.assertEqual(self.follow((400, -5)), [zoom])

    def test_zooms_in_without_lag_once_the_shot_is_over(self):
        far, = self.follow((400, -300))
        zooms = self.follow(*[None] * 200)
        self.assertTrue(1 < zooms[0] < far)
        self.assertEqual(zooms[-1], 1)


class FrameStatsTest(unittest.TestCase):
    def test_reports_rate_and_slowest_frame_of_each_period(self):
        from slingshot.display import FrameStats
        stats = FrameStats()
        self.assertEqual(stats.text, "")
        for n in range(FrameStats.PERIOD * 20 + 1):
            stats.add(n / 20, 0.041 if n == 5 else 0.02)
        self.assertEqual(stats.text, "20 fps, worst 41 ms")
        for n in range(1, FrameStats.PERIOD * 10 + 1):
            stats.add(FrameStats.PERIOD + n / 10, 0.03)
        self.assertEqual(stats.text, "10 fps, worst 30 ms")


if __name__ == "__main__":
    unittest.main()
