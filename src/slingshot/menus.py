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

from slingshot.ai import LEVELS
from slingshot.menu import ABOUT, HELP, TOUCH_HELP, Button, Choice, Heading, Menu, Stepper, TitleMenu, Toggle
from slingshot.settings import Settings

class Menus:
    """ The menus of the game and which of them is shown. """

    def __init__(self, game):
        self.game = game
        preferences = game.preferences

        def opens(menu):
            return lambda: self.open(menu)

        def not_random():
            return not preferences.random

        back = Button("Back", self.back)
        self.help = Menu("How to play", [back], TOUCH_HELP if Settings.TOUCH else HELP, width=560)
        self.about = Menu("Slingshot " + Settings.VERSION, [back], ABOUT, width=600)
        self.settings = Menu("Settings", [
            Heading("Match"),
            Choice("AI opponent", preferences, "ai_player", LEVELS, hint="The computer controls the ship on the right"),
            Stepper("Rounds", preferences, "max_rounds", 0, 100, zero="Unlimited",
                    hint="Rounds until a winner is declared"),
            Stepper("Max turns", preferences, "max_turns", 0, 20, 10, zero="No limit",
                    hint="A round is a draw after this many shots without a hit"),
            Stepper("Max Planets", preferences, "max_planets", 0, 8, zero="Off",
                    hint="Each round has either planets or black holes"),
            Stepper("Max Black Holes", preferences, "max_blackholes", 0, 3, zero="Off",
                    hint="Invisible, with massive gravity"),
            Stepper("Shot timeout", preferences, "timeout", 500, 2000, 250, hint="How long a missile can fly"),
            Heading("Style"),
            Toggle("Surprise me", preferences, "random", hint="Pick a random mix of the styles below every round"),
            Toggle("Fixed power", preferences, "fixed_power", enabled=not_random, hint="Every shot has the same power"),
            Toggle("Bouncing walls", preferences, "bounce", enabled=not_random,
                   hint="Missiles bounce off the edges of the screen"),
            Heading("Display and sound"),
            *([] if Settings.WEB else [
                Toggle("Fullscreen", preferences, "fullscreen", game.view.set_fullscreen, hint="Applies immediately")]),
            Toggle("Particles", Settings, "PARTICLES", hint="Debris from explosions. Applies immediately"),
            Toggle("Sound effects", Settings, "SOUND", hint="Applies immediately"),
            Button("Start game with these settings", self.ask_new_game, enabled=preferences.changed,
                   hint="Match and style changes apply to the next game"),
            back,
        ], width=460)
        self.confirm = Menu("Start a new game?", [
            Button("Start new game", game.start),
            Button("Cancel", self.back),
        ])
        common = [
            Button("Settings", opens(self.settings)),
            Button("How to play", opens(self.help)),
            Button("About", opens(self.about)),
        ]
        if not Settings.WEB:
            common.append(Button("Quit", game.quit))
        self.pause = Menu("Paused", [Button("Resume", self.back), Button("New game", self.ask_new_game), *common])
        self.title = TitleMenu("Slingshot", [Button("Play", game.start), *common])
        self.current = self.title

    def open(self, menu):
        """ Show a menu on top of the current one, if any. """
        self.game.controls.release_all()
        menu.parent = self.current
        menu.reset()
        self.current = menu

    def back(self):
        if self.current is not self.title:
            self.current = self.current.parent

    def close(self):
        self.current = None

    def escape(self):
        if self.current is None:
            self.open(self.pause)
        else:
            self.back()

    def ask_new_game(self):
        if not self.game.started:
            self.game.start()
            return
        self.confirm.body = ["This resets the scores", ""]
        if self.game.preferences.changed():
            self.confirm.body.insert(1, "and applies your new settings.")
        else:
            self.confirm.body[0] += "."
        self.open(self.confirm)
