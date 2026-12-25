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

"""
The game logic works in playfield units: Settings.WIDTH x Settings.HEIGHT.
Drawing happens in pixels, Settings.SCALE of which make up one unit.
"""

import math
from functools import lru_cache

import pygame

from slingshot.settings import Settings

WHITE = (255, 255, 255)

def configure(desktop):
    """
    Fit the playfield to a desktop of the given size.

    Wide desktops get a wider playfield, narrow ones keep the minimum width.

    @return: size of a frame in pixels

    """
    width, height = desktop
    Settings.SCALE = min(width / Settings.MIN_WIDTH, height / Settings.HEIGHT)
    Settings.WIDTH = round(width / Settings.SCALE)
    return width, min(height, px(Settings.HEIGHT))

def landscape_frame(screen, pixels):
    """ Return a frame size with about that many pixels and the shape of a screen held sideways. """
    aspect = max(screen) / min(screen)
    height = math.sqrt(pixels / aspect)
    return round(height * aspect), round(height)

def px(*units):
    """ Convert playfield units to pixels: a number, or a tuple if several are given. """
    pixels = tuple(round(u * Settings.SCALE) for u in units)
    return pixels if len(pixels) > 1 else pixels[0]

def scaled(image):
    """ Return an image, drawn at one pixel per unit, at the display scale. """
    return pygame.transform.smoothscale(image, px(*image.get_size()))

def cover(image, size):
    """ Scale an image to fill the given size, cropping what sticks out. """
    factor = max(size[0] / image.get_width(), size[1] / image.get_height())
    image = pygame.transform.smoothscale(image, [math.ceil(n * factor) for n in image.get_size()])
    rect = pygame.Rect((0, 0), size)
    rect.center = image.get_rect().center
    return image.subsurface(rect.clamp(image.get_rect())).copy()

def project(pos, zoom):
    """ Return where a position appears when zoomed out from the center. Both are in units. """
    return tuple(size / 2 + (n - size / 2) / zoom for n, size in zip(pos, (Settings.WIDTH, Settings.HEIGHT)))

def shrink(image, zoom):
    """ Scale an image down by a zoom factor. """
    if zoom == 1:
        return image
    result = pygame.transform.smoothscale(image, [max(1, round(n / zoom)) for n in image.get_size()])
    result.set_colorkey(image.get_colorkey())
    result.set_alpha(image.get_alpha())
    return result

def draw_sprites(surface, sprites, zoom=1):
    """ Draw sprites, which have an image in pixels and a position in units. """
    for sprite in sprites:
        image = shrink(sprite.image, zoom)
        surface.blit(image, image.get_rect(center=px(*project(sprite.get_pos(), zoom))))

class FrameStats:
    """ Measures how smoothly the game runs. """

    PERIOD = 3 # seconds between reports

    def __init__(self):
        self.text = ""
        self.since = None
        self.durations = []

    def add(self, now, duration):
        """ Count a frame that was shown now and took some time to make. Both are in seconds. """
        if self.since is None:
            self.since = now
            return
        self.durations.append(duration)
        if now - self.since >= self.PERIOD:
            self.text = "%.0f fps, worst %.0f ms" % (len(self.durations) / (now - self.since), max(self.durations) * 1000)
            self.since = now
            self.durations = []

class Camera:
    """
    Zooms out as far as needed to show a missile outside of the playfield.

    The zoom is the size of the visible area relative to the playfield.

    """

    # Distances from the center, where 1 is the edge of the playfield:
    # Missiles further out than this are followed.
    START = 0.95
    # Missiles leave the game here, see Particle.in_range
    END = 3
    # Rounds the corners, so that the zoom changes smoothly when a missile passes one
    ROUNDNESS = 6
    # Ticks to wait before zooming in, in case the missile leaves the playfield again
    LAG = Settings.FPS
    # Part of the remaining way to zoom in per tick
    ZOOM_IN_SPEED = 0.06

    def __init__(self):
        self.reset()

    def reset(self):
        self.zoom = 1
        self.wait = 0

    def needed_zoom(self, pos):
        """ Return the zoom that shows a position near the edge of the screen, or 1 if it is further inside. """
        distance = sum(abs(2 * n / size - 1) ** self.ROUNDNESS
                       for n, size in zip(pos, (Settings.WIDTH, Settings.HEIGHT))) ** (1 / self.ROUNDNESS)
        if distance <= self.START:
            return 1
        # Drift from START to the edge of the screen, so that missiles always move outwards.
        progress = (distance - self.START) / (self.END - self.START)
        return distance / (self.START + (1 - self.START) * progress)

    def follow(self, pos):
        """ Advance by one tick. The position is that of the missile, or None without one. """
        needed = 1 if pos is None else self.needed_zoom(pos)
        if needed > 1:
            self.zoom = max(self.zoom, needed)
            self.wait = self.LAG
        elif pos is not None and self.wait > 0:
            self.wait -= 1
        else:
            self.wait = 0
            self.zoom += (1 - self.zoom) * self.ZOOM_IN_SPEED
            if self.zoom < 1.002:
                self.zoom = 1

def draw_line(surface, color, start, end):
    """ Draw an antialiased line, one unit thick, between two positions in units. """
    (x1, y1), (x2, y2) = ([n * Settings.SCALE for n in pos] for pos in (start, end))
    steep = abs(y2 - y1) > abs(x2 - x1)
    thickness = px(1)
    for i in range(thickness):
        offset = i - (thickness - 1) // 2
        dx, dy = (offset, 0) if steep else (0, offset)
        pygame.draw.aaline(surface, color, (x1 + dx, y1 + dy), (x2 + dx, y2 + dy))

def write(surface, text, font, color, **position):
    """ Draw text at a position in units, such as midleft=(x, y). """
    txt = font.render(text, True, color)
    surface.blit(txt, txt.get_rect(**{anchor: px(*pos) for anchor, pos in position.items()}))

@lru_cache(maxsize=128)
def rounded(size, radius, color, border=None):
    """ Return a smooth box with round corners. All lengths are in pixels. """
    zoom = 2
    large = pygame.Surface((size[0] * zoom, size[1] * zoom), pygame.SRCALPHA)
    # Smoothing mixes in the color of transparent pixels, too.
    large.fill((*(border or color)[:3], 0))
    rect = large.get_rect()
    if border:
        pygame.draw.rect(large, border, rect, border_radius=radius * zoom)
        inset = px(1) * zoom
        rect = rect.inflate(-2 * inset, -2 * inset)
        radius -= px(1)
    pygame.draw.rect(large, color, rect, border_radius=radius * zoom)
    return pygame.transform.smoothscale(large, size)

def placement(frame_size, window_size):
    """ Return where a frame is shown in a window: as large as fits, centered. """
    return pygame.Rect((0, 0), frame_size).fit(pygame.Rect((0, 0), window_size))

def window_to_units(pos, frame_size, window_size):
    """ Convert a position in the window, such as the mouse, to playfield units. """
    rect = placement(frame_size, window_size)
    factor = frame_size[0] / rect.width / Settings.SCALE
    return (pos[0] - rect.x) * factor, (pos[1] - rect.y) * factor

def present(frame, window):
    """ Show a frame as large as fits in the window, centered on black. """
    if frame.get_size() == window.get_size():
        window.blit(frame, (0, 0))
        return
    rect = placement(frame.get_size(), window.get_size())
    window.fill((0, 0, 0))
    window.blit(pygame.transform.smoothscale(frame, rect.size), rect)
