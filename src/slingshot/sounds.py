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

import pygame

from slingshot.general import get_data_path
from slingshot.settings import Settings

NAMES = ("fire", "bounce", "impact", "blackhole", "explosion", "win")

class Sounds:
    """ The sound effects. Silent without an audio device. """

    def __init__(self):
        try:
            pygame.mixer.init()
        except pygame.error as message:
            print("No sound:", message)
            self.sounds = {}
        else:
            self.sounds = {name: pygame.mixer.Sound(get_data_path(name + ".ogg")) for name in NAMES}

    def play(self, name, then=None):
        """ Play a sound, and optionally another one after it. """
        if not Settings.SOUND or not self.sounds:
            return
        channel = self.sounds[name].play()
        # There is no channel when too many sounds are playing.
        if channel and then:
            channel.queue(self.sounds[then])
