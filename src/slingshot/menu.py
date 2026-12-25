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

"""
Menus are lists of rows, operated by keyboard or mouse.

Layout and mouse positions are in playfield units, see display.py.
"""

import pygame

from slingshot.display import px, rounded
from slingshot.settings import Settings

TEXT = (232, 236, 248)
MUTED = (146, 156, 188)
DISABLED = (84, 92, 120)
ACCENT = (96, 176, 255)
ON_ACCENT = (8, 14, 32)
PANEL = (14, 19, 40, 240)
PANEL_BORDER = (58, 70, 112)
BUTTON = (44, 54, 92, 200)
FOCUS = (54, 68, 118, 200)
TRACK = (62, 72, 108)

TOUCH_HINT = "Tap to choose"
KEYBOARD_HINT = "Arrow keys or mouse to choose  ·  Enter to select  ·  Esc to go back"

ABOUT = [
"Copyright (C) 2007 Jonathan Musther <jmusther@gmail.com>",
"Copyright (C) 2007 Bart Mak",
"Copyright (C) 2009 Marcus Dreier <m-rei@gmx.net>",
"Copyright (C) 2010 Ryan Kavanagh <ryanakca@kubuntu.org>",
"",
"Slingshot is free software; you can redistribute it and/or modify",
"it under the terms of the GNU General Public License as published by",
"the Free Software Foundation; either version 2 of the License, or",
"(at your option) any later version.",
"",
"Slingshot is distributed in the hope that it will be useful,",
"but WITHOUT ANY WARRANTY; without even the implied warranty of",
"MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the",
"GNU General Public License for more details.",
"",
"You should have received a copy of the GNU General Public License",
"along with Slingshot; if not, write to the Free Software",
"Foundation, Inc., 51 Franklin St, Fifth Floor, Boston, MA  02110-1301 USA",
"",
"http://github.com/ryanakca/slingshot",
""]

# A pair is a key and what it does.
RULES = [
"Hit the other ship. Planets bend the path of your missile, so aim",
"around them and let gravity do the work.",
"",
"A hit scores points, and more if it takes you few attempts.",
"Hitting yourself costs a lot.",
""]

HELP = RULES + [
("Left / Right", "Rotate the ship"),
("Up / Down", "Change the power"),
("Shift", "Hold for larger steps"),
("Ctrl", "Hold for smaller steps"),
("Alt", "Hold for very small steps"),
("Space / Enter", "Fire, or start the next round"),
("Esc", "Pause"),
""]

TOUCH_HELP = RULES + [
("Arrows", "Rotate the ship"),
("−  /  +", "Change the power"),
("Fire", "Fire, or start the next round"),
"",
"Tap for one step. Hold to keep going.",
""]

def write(surface, text, font, color, **position):
    """ Draw text at a position in units, such as midleft=(x, y). """
    txt = font.render(text, True, color)
    surface.blit(txt, txt.get_rect(**{anchor: px(*pos) for anchor, pos in position.items()}))

def draw_box(surface, rect, radius, color, border=None):
    """ Draw a rounded box over a rectangle in units. """
    surface.blit(rounded(px(*rect.size), px(radius), color, border), px(*rect.topleft))

class Row:
    HEIGHT = 32

    def __init__(self, label, hint="", enabled=lambda: True):
        self.label = label
        self.hint = hint
        self.enabled = enabled

    def activate(self):
        pass

    def adjust(self, step):
        """ React to the left (-1) or right (1) key. """

    def click(self, pos, rect):
        self.activate()

    def draw(self, surface, rect, focused):
        if focused:
            draw_box(surface, rect.inflate(0, -2), 6, FOCUS)
        write(surface, self.label, Settings.menu_font, TEXT if self.enabled() else DISABLED,
              midleft=(rect.left + 12, rect.centery))

class Heading(Row):
    HEIGHT = 27

    def __init__(self, label):
        Row.__init__(self, label, enabled=lambda: False)

    def draw(self, surface, rect, focused):
        write(surface, self.label.upper(), Settings.hint_font, ACCENT, bottomleft=(rect.left + 12, rect.bottom - 3))

class Button(Row):
    HEIGHT = 40

    def __init__(self, label, action, **options):
        Row.__init__(self, label, **options)
        self.action = action

    def activate(self):
        self.action()

    def draw(self, surface, rect, focused):
        draw_box(surface, rect.inflate(0, -6), 8, ACCENT if focused else BUTTON)
        color = ON_ACCENT if focused else TEXT if self.enabled() else DISABLED
        write(surface, self.label, Settings.menu_font, color, center=rect.center)

class Toggle(Row):
    """ An on/off switch for an attribute of an object. """

    def __init__(self, label, owner, attr, on_change=None, **options):
        Row.__init__(self, label, **options)
        self.owner = owner
        self.attr = attr
        self.on_change = on_change

    def set(self, value):
        if value != getattr(self.owner, self.attr):
            setattr(self.owner, self.attr, value)
            if self.on_change:
                self.on_change(value)

    def activate(self):
        self.set(not getattr(self.owner, self.attr))

    def adjust(self, step):
        self.set(step > 0)

    def draw(self, surface, rect, focused):
        Row.draw(self, surface, rect, focused)
        on, enabled = getattr(self.owner, self.attr), self.enabled()
        track = pygame.Rect(0, 0, 38, 20)
        track.midright = (rect.right - 12, rect.centery)
        knob = pygame.Rect(track.right - 17 if on else track.left + 3, track.top + 3, 14, 14)
        draw_box(surface, track, 10, ACCENT if on and enabled else TRACK)
        draw_box(surface, knob, 7, TEXT if enabled else DISABLED)

class Stepper(Row):
    """ A number between two arrows, for an attribute of an object. """

    def __init__(self, label, owner, attr, low, high, step=1, zero="0", **options):
        Row.__init__(self, label, **options)
        self.owner = owner
        self.attr = attr
        self.low = low
        self.high = high
        self.step = step
        self.zero = zero

    def text(self):
        return str(getattr(self.owner, self.attr) or self.zero)

    def adjust(self, step):
        value = getattr(self.owner, self.attr) + step * self.step
        setattr(self.owner, self.attr, max(self.low, min(self.high, value)))

    def arrows(self, rect):
        """ Return the clickable areas for less and more. """
        more = pygame.Rect(rect.right - 32, rect.top, 32, rect.height)
        return more.move(-120, 0), more

    def click(self, pos, rect):
        less, more = self.arrows(rect)
        if less.collidepoint(pos):
            self.adjust(-1)
        elif more.collidepoint(pos):
            self.adjust(1)

    def draw(self, surface, rect, focused):
        Row.draw(self, surface, rect, focused)
        enabled, value = self.enabled(), getattr(self.owner, self.attr)
        less, more = self.arrows(rect)
        for area, direction, limit in ((less, -1, self.low), (more, 1, self.high)):
            x, y = area.center
            color = ACCENT if enabled and value != limit else DISABLED
            points = [px(x - 3 * direction, y - 6), px(x + 4 * direction, y), px(x - 3 * direction, y + 6)]
            pygame.draw.polygon(surface, color, points)
        write(surface, self.text(), Settings.menu_font, TEXT if enabled else DISABLED,
              center=((less.centerx + more.centerx) / 2, rect.centery))

class Choice(Stepper):
    """ One of several names, for an attribute that holds its index. """

    def __init__(self, label, owner, attr, names, **options):
        Stepper.__init__(self, label, owner, attr, 0, len(names) - 1, **options)
        self.names = names

    def text(self):
        return self.names[getattr(self.owner, self.attr)]

class Menu:
    PADDING = 24
    TITLE_HEIGHT = 44
    LINE_HEIGHT = 18
    KEY_HEIGHT = 28
    FOOTER_HEIGHT = 24

    def __init__(self, title, rows, body=(), width=320):
        self.title = title
        self.rows = rows
        self.body = body
        self.width = width
        self.parent = None
        self.reset()

    def reset(self):
        """ Focus the first row that can be used. """
        self.focus = -1
        self.move(1)

    def move(self, step):
        """ Focus the next usable row in the given direction. """
        self.focus = (self.focus + step) % len(self.rows)
        while not self.rows[self.focus].enabled():
            self.focus = (self.focus + step) % len(self.rows)

    def activate(self):
        self.rows[self.focus].activate()

    def adjust(self, step):
        self.rows[self.focus].adjust(step)

    def row_at(self, pos):
        """ Return index and rectangle of the usable row at a position, or None. """
        for i, rect in enumerate(self.layout()):
            if rect.collidepoint(pos) and self.rows[i].enabled():
                return i, rect
        return None

    def hover(self, pos):
        found = self.row_at(pos)
        if found:
            self.focus = found[0]

    def click(self, pos):
        found = self.row_at(pos)
        if found:
            self.focus, rect = found
            self.rows[self.focus].click(pos, rect)

    def line_height(self, line):
        return self.LINE_HEIGHT if isinstance(line, str) else self.KEY_HEIGHT

    def footer_height(self):
        return self.FOOTER_HEIGHT if any(row.hint for row in self.rows) else 0

    def rect(self):
        height = (self.TITLE_HEIGHT + sum(map(self.line_height, self.body)) + sum(row.HEIGHT for row in self.rows)
                  + self.footer_height() + self.PADDING)
        rect = pygame.Rect(0, 0, self.width, height)
        rect.center = (Settings.WIDTH // 2, Settings.HEIGHT // 2)
        return rect

    def layout(self):
        """ Return the rectangle of each row. """
        area = self.rect()
        y = area.top + self.PADDING // 2 + self.TITLE_HEIGHT + sum(map(self.line_height, self.body))
        result = []
        for row in self.rows:
            result.append(pygame.Rect(area.left + self.PADDING, y, area.width - 2 * self.PADDING, row.HEIGHT))
            y += row.HEIGHT
        return result

    def draw_background(self, surface, area):
        draw_box(surface, area, 14, PANEL, PANEL_BORDER)
        write(surface, self.title, Settings.heading_font, TEXT,
              center=(area.centerx, area.top + self.PADDING // 2 + self.TITLE_HEIGHT // 2 - 4))

    def draw_body(self, surface, area):
        x, y = area.left + self.PADDING, area.top + self.PADDING // 2 + self.TITLE_HEIGHT
        for line in self.body:
            height = self.line_height(line)
            middle = y + height // 2
            if isinstance(line, str):
                write(surface, line, Settings.font, MUTED, midleft=(x, middle))
            else:
                key, meaning = line
                cap = pygame.Rect(x, y + 2, 120, height - 4)
                draw_box(surface, cap, 5, BUTTON, PANEL_BORDER)
                write(surface, key, Settings.font, TEXT, center=cap.center)
                write(surface, meaning, Settings.font, MUTED, midleft=(cap.right + 16, middle))
            y += height

    def draw(self, surface):
        area = self.rect()
        self.draw_background(surface, area)
        self.draw_body(surface, area)
        for i, (row, rect) in enumerate(zip(self.rows, self.layout())):
            row.draw(surface, rect, i == self.focus)
        write(surface, self.rows[self.focus].hint, Settings.hint_font, MUTED,
              center=(area.centerx, area.bottom - self.PADDING // 2 - self.FOOTER_HEIGHT // 2 + 4))

class TitleMenu(Menu):
    """ The first screen: a large title without a panel. """

    TITLE_HEIGHT = 130

    def draw_background(self, surface, area):
        write(surface, self.title, Settings.title_font, TEXT, midtop=(area.centerx, area.top))
        write(surface, "Bend your shots around the planets", Settings.menu_font, ACCENT,
              midtop=(area.centerx, area.top + 80))
        write(surface, TOUCH_HINT if Settings.TOUCH else KEYBOARD_HINT, Settings.hint_font, MUTED,
              midbottom=(area.centerx, Settings.HEIGHT - 24))
