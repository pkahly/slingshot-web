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
The choices made in the settings menu, kept in a file.
"""

import os

from slingshot.settings import Settings

SETTINGS_DIR = os.path.expanduser("~/.slingshot")
SETTINGS_FILE = os.path.join(SETTINGS_DIR, "settings")

# (name in the settings file, Preferences attribute, Settings attribute)
# Changes to the Preferences attribute take effect when a new game starts.
GAME_SETTINGS = (
    ("AI_Player", "ai_player", "AI_PLAYER"),
    ("Bounce", "bounce", "BOUNCE"),
    ("Fixed_Power", "fixed_power", "FIXED_POWER"),
    ("Random", "random", "RANDOM"),
    ("Max_Planets", "max_planets", "MAX_PLANETS"),
    ("Max_Blackholes", "max_blackholes", "MAX_BLACKHOLES"),
    ("Timeout", "timeout", "MAX_FLIGHT"),
    ("Rounds", "max_rounds", "MAX_ROUNDS"),
    ("Max_Turns", "max_turns", "MAX_TURNS"),
)

class Preferences:

    def __init__(self):
        self.load()

    def pending(self):
        return {active: getattr(self, pending) for _, pending, active in GAME_SETTINGS}

    def changed(self):
        """ Return whether a new game would have other settings than the current one. """
        return self.applied != self.pending()

    def apply(self):
        # Random styles change Settings, but not this.
        self.applied = self.pending()
        for active, value in self.applied.items():
            setattr(Settings, active, value)

    def read(self):
        """ Return the stored text, which is empty if there is none. """
        if not os.path.exists(SETTINGS_FILE):
            return ""
        with open(SETTINGS_FILE) as f:
            return f.read()

    def write(self, text):
        os.makedirs(SETTINGS_DIR, exist_ok=True)
        with open(SETTINGS_FILE, "w") as f:
            f.write(text)

    def load(self):
        saved = {}
        for line in self.read().splitlines():
            try:
                key, number = line.split(":")
                saved[key] = int(number)
            except ValueError:
                pass # keeps the default

        def value(key, default):
            return type(default)(saved.get(key, default))

        for key, pending, active in GAME_SETTINGS:
            setattr(self, pending, value(key, getattr(Settings, active)))
        self.fullscreen = value("Fullscreen", Settings.FULLSCREEN)
        Settings.PARTICLES = value("Particles", Settings.PARTICLES)
        Settings.SOUND = value("Sound", Settings.SOUND)
        self.saved = self.text()

    def text(self):
        values = [(key, getattr(self, pending)) for key, pending, _ in GAME_SETTINGS]
        values += [("Fullscreen", self.fullscreen), ("Particles", Settings.PARTICLES), ("Sound", Settings.SOUND)]
        return "".join("%s: %d\n" % item for item in values)

    def save(self):
        self.saved = self.text()
        self.write(self.saved)

    def save_changes(self):
        if self.text() != self.saved:
            self.save()
