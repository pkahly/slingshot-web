import math
import unittest
from unittest import mock

from support import GameTestCase

import pygame


class PhysicsTest(GameTestCase):
    def test_explosion_growth(self):
        player = self.game.players[1]
        sizes = []
        for _ in range(6):
            player.update_explosion()
            sizes.append(player.image.get_width())
        self.assertEqual(sizes, [55, 88, 100, 88, 55, 0])

    def test_planet_gravity_bends_shot(self):
        self.start()
        self.set_planets(self.planet((400, 450)))
        self.place_ship(1, 200)
        self.game.missile.launch(self.game.players[1], [])
        self.game.missile.update(self.game.planetsprites, self.game.players)
        self.assertGreater(self.game.missile.v[1], 0)

    def test_ships_keep_their_images_between_rounds(self):
        with mock.patch("pygame.image.load", wraps=pygame.image.load) as load:
            self.game.players[1].init()
        load.assert_not_called()

    def test_ship_rotates_full_circle(self):
        player = self.game.players[1]
        for _ in range(720):
            player.change_angle(0.5)
        self.assertAlmostEqual(player.get_angle(), 90)

    def particle(self, pos, v):
        from slingshot.particle import Particle
        p = Particle(pos)
        p.v = v
        return p

    def test_gravity_is_inverse_square(self):
        pulls = []
        for distance in (100, 200):
            p = self.particle((400 - distance, 300), (0, 0))
            p.update([self.planet()])
            pulls.append(p.v[0])
        # g * mass / distance**2
        self.assertAlmostEqual(pulls[0], 120 * 64 / 100**2)
        self.assertAlmostEqual(pulls[0] / pulls[1], 4)

    def test_opposing_planets_cancel(self):
        p = self.particle((400, 300), (0, 0))
        p.update([self.planet((200, 300)), self.planet((600, 300))])
        self.assertAlmostEqual(p.v[0], 0)

    def test_straight_line_without_planets(self):
        p = self.particle((100, 100), (3, 4))
        for _ in range(10):
            self.assertEqual(p.update([]), 1)
        self.assertEqual(p.get_pos(), (130, 140))
        self.assertEqual(p.flight, self.Settings.MAX_FLIGHT - 10)

    def test_impact_lands_on_planet_surface(self):
        planet = self.planet(mass=0)
        p = self.particle((340, 300), (30, 0))
        self.assertEqual(p.update([planet]), 0)
        self.assertAlmostEqual(math.dist(p.get_impact_pos(), planet.get_pos()), 50, delta=2)

    def test_particle_at_planet_centre_is_thrown_out(self):
        p = self.particle((400, 300), (0, 0))
        self.assertEqual(p.update([self.planet()]), 0)
        self.assertFalse(p.in_range())

    def test_black_hole_swallows(self):
        hole = self.blackhole((400, 300))
        p = self.particle((390, 300), (0, 0))
        with mock.patch.object(self.Settings, "g", 0):
            self.assertEqual(p.update([hole]), -1)
        self.assertEqual(p.get_pos(), (400, 300))

    def test_leaving_the_area_ends_flight(self):
        p = self.particle((-790, 300), (-20, 0))
        self.assertEqual(p.update([]), 0)
        self.assertFalse(p.visible())

    def test_bounce_reflects_off_each_wall(self):
        self.Settings.BOUNCE = True
        cases = (((790, 300), (20, 4), (-20, 4), (799, 301.8)), ((10, 300), (-20, 4), (20, 4), (0, 302)),
                 ((400, 590), (4, 20), (4, -20), (401.8, 599)), ((400, 10), (4, -20), (4, 20), (402, 0)))
        for pos, v, reflected, contact in cases:
            with self.subTest(pos=pos):
                p = self.particle(pos, v)
                self.assertEqual(p.update([]), 1)
                self.assertEqual(p.v, reflected)
                self.assertAlmostEqual(p.pos[0], contact[0])
                self.assertAlmostEqual(p.pos[1], contact[1])

    def test_hits_are_checked_along_the_path_flown(self):
        """The path ends at a wall or planet, whatever the velocity is afterwards."""
        self.Settings.BOUNCE = True
        for pos, v, planets in (((789, 300), (30, 0), []), ((340, 300), (30, 0), [self.planet(mass=0)])):
            with self.subTest(pos=pos):
                missile = self.game.missile
                missile.launch(self.game.players[1], [])
                missile.pos, missile.v = pos, v
                ships = [mock.Mock(**{"hit.return_value": False}) for _ in range(3)]
                missile.update(planets, ships)
                checked = [call.args[0][0] for call in ships[2].hit.call_args_list]
                self.assertEqual(checked[0], pos[0])
                self.assertEqual(checked, sorted(checked))
                self.assertLessEqual(checked[-1], missile.pos[0])

    def test_bounce_near_a_corner(self):
        self.Settings.BOUNCE = True
        for v, reflected, contact in (((20, 10), (-20, 10), (799, 597)), ((10, 20), (-10, -20), (797, 599))):
            with self.subTest(v=v):
                p = self.particle((795, 595), v)
                self.assertEqual(p.update([]), 1)
                self.assertEqual(p.v, reflected)
                self.assertAlmostEqual(p.pos[0], contact[0])
                self.assertAlmostEqual(p.pos[1], contact[1])

    def test_intersection(self):
        from slingshot.general import get_intersect
        x, y = get_intersect((0, 0), 10, (-20, 0), (0, 0))
        self.assertAlmostEqual(x, -11)  # backed off by 5% of the step
        self.assertAlmostEqual(y, 0)
        self.assertEqual(get_intersect((0, 0), 10, (-20, 50), (0, 50)), (4000.0, 3000.0))
        x, y = get_intersect((0, 0), 10, (0, 0), (20, 0))
        self.assertAlmostEqual(x, 9)

    def assert_separate(self, bodies):
        for i, p in enumerate(bodies):
            for q in bodies[i + 1:]:
                self.assertGreater(math.dist(p.get_pos(), q.get_pos()), p.get_radius() + q.get_radius())

    def test_generated_planets_fit_without_overlap(self):
        self.Settings.MAX_PLANETS = 8
        for _ in range(40):
            planets = list(self.game.create_planets())
            self.assertIn(len(planets), range(2, 9))
            for i, p in enumerate(planets):
                for q in planets[i + 1:]:
                    # Room for a missile to pass, and more between heavy planets
                    gap = 0.5 * (p.r + q.r) + 0.1 * (p.mass + q.mass)
                    self.assertGreaterEqual(math.dist(p.pos, q.pos) + 1e-9, p.r + q.r + gap)
            self.assertEqual(len({p.get_n() for p in planets}), len(planets))
            self.assert_separate(planets)
            for p in planets:
                self.assertTrue(self.game.view.screen.get_rect().contains(p.image.get_rect(center=p.pos)))

    def test_generated_black_holes(self):
        self.Settings.MAX_PLANETS, self.Settings.MAX_BLACKHOLES = 0, 3
        for _ in range(40):
            holes = list(self.game.create_planets())
            self.assertIn(len(holes), range(1, 4))
            self.assert_separate(holes)

    def test_levels_mix_planets_and_black_holes(self):
        both, planets, holes = {"Planet", "Blackhole"}, {"Planet"}, {"Blackhole"}
        for max_planets, max_blackholes, expected in ((4, 3, both), (4, 0, planets), (0, 3, holes), (0, 0, set())):
            with self.subTest(max_planets=max_planets, max_blackholes=max_blackholes):
                self.Settings.MAX_PLANETS, self.Settings.MAX_BLACKHOLES = max_planets, max_blackholes
                levels = [{p.type for p in self.game.create_planets()} for _ in range(40)]
                self.assertEqual(set().union(*levels), expected)
                self.assertTrue(all(len(level) <= 1 for level in levels))

    def test_one_planet(self):
        self.Settings.MAX_PLANETS = 1
        self.assertEqual(len(self.game.create_planets()), 1)

    def test_launch_speed_and_direction(self):
        ship = self.place_ship(1)
        self.game.missile.launch(ship, [])
        self.assertAlmostEqual(self.game.missile.v[0], 10)
        self.assertAlmostEqual(self.game.missile.v[1], 0)

    def test_power_limits(self):
        ship = self.game.players[1]
        ship.change_power(10000)
        self.assertEqual(ship.get_power(), self.Settings.MAXPOWER)
        ship.change_power(-10000)
        self.assertEqual(ship.get_power(), 0)

    def test_fixed_power(self):
        self.Settings.FIXED_POWER = True
        ship = self.game.players[1]
        ship.init()
        ship.change_power(50)
        self.assertEqual(ship.get_power(), self.Settings.POWER)

    def test_angle_wraps(self):
        ship = self.game.players[1]
        ship.change_angle(-100)
        self.assertEqual(ship.get_angle(), 350)
        ship.change_angle(20)
        self.assertEqual(ship.get_angle(), 10)

    def test_hit_uses_ship_shape(self):
        ship = self.game.players[1]
        self.assertTrue(ship.hit(ship.rect.center))
        self.assertTrue(ship.shot)
        self.assertFalse(ship.hit(ship.rect.topleft))
        self.assertFalse(ship.hit((400, 300)))

    def test_missing_image_exits(self):
        from slingshot.general import load_image
        with mock.patch("pygame.image.load", side_effect=pygame.error("gone")), mock.patch("builtins.print"):
            self.assertRaises(SystemExit, load_image, "missing.png")


if __name__ == "__main__":
    unittest.main()
