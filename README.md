# Slingshot

A two-dimensional strategy game where two players attempt to shoot one another through a section of space populated
by planets. The shots, once fired, are affected by the gravity of the planets.

Play at https://pkahly.github.io/slingshot-web/

On phones and tablets the game shows on-screen buttons. With a mouse it is played with the keyboard, see "How to play"
in the menu. On a phone, tap the page to play in fullscreen. iPhones only do so from the Home Screen:
Share > Add to Home Screen. On Android, use the browser menu > Add to Home screen > Install.

This is a modified version of https://github.com/ryanakca/slingshot: Python 3 and pygame 2, no network play, an AI
opponent and touch controls.

## Desktop version

Requires Python 3.8 and pygame 2.0.0 or higher. On Debian/Ubuntu: `sudo apt install python3-pygame`

    ./run.sh

Or install it with `pip install .`

## Web version

Every push to `main` is built, tested and published on GitHub Pages, see `.github/workflows/deploy.yml`.

To try it locally:

    web/build.sh
    python3 -m http.server 8123 -d build/web/slingshot/build/web

Then open http://127.0.0.1:8123. On `localhost`, pygbag looks for its packages on a development server instead.

The build uses pygbag, which it installs into `build/venv`. The page loads Python from pygbag's site.

Add `?fps` to the address to see the frame rate.

## Sound effects

`tools/make_sounds.py` generates them. It requires numpy and ffmpeg.

## Tests

    python3 -m unittest discover tests

Before publishing, `web/check.py` also plays the built site in Chromium, as a desktop and as a phone. To run it locally:

    web/build.sh
    build/venv/bin/pip install playwright==1.66.1
    build/venv/bin/playwright install --only-shell chromium
    build/venv/bin/python web/check.py

## History

Slingshot was created by Jonathan Musther and Bart Mak.
The old website used to be www.slingshot-game.org

Slingshot was unmaintained by 2008 and the old website had disappeared by
2008/2009.

It was later extended in 2009 by Marcus Dreier <m-rei@gmx.net>. He:

 - Added network support
 - Fixed crashing when pressing cursors at welcome and help screen
 - Added fine adjustments for all keyboard bindings (shift, ctrl, alt)
 - Replaced the deprecated range function with xrange
 - Removed some of pygame's deprecation warnings
 - Switched to a more consistent code format

The original is maintained by Ryan Kavanagh <ryanakca@kubuntu.org>. If
someone is interested in helping with upstream maintainership and give slingshot
some love, please feel free.

## License

Copyright:

    Slingshot itself:
      Copyright (C) 2007 Jonathan Musther <jmusther@gmail.com>
      Copyright (C) 2007 Bart Mak
      Copyright (C) 2009 Marcus Dreier <m-rei@gmx.net>
      Copyright (C) 2010 Ryan Kavanagh <ryanakca@kubuntu.org>
    slingshot/data/FreeSansBold.ttf:
      Copyright (C) 2002, 2003, 2005, 2008 Free Software Foundation

Slingshot is free software, released under the GNU General Public License, version 2 or later, see LICENSE.
