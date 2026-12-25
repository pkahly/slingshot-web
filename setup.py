#!/usr/bin/env python3
# Copyright (C) 2010 Ryan Kavanagh <ryanakca@kubuntu.org>
#
# Slingshot is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# Slingshot is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with Slingshot; if not, write to the Free Software
# Foundation, Inc., 51 Franklin St, Fifth Floor, Boston, MA  02110-1301 USA


from setuptools import setup

data_files = [('share/applications', ['data/slingshot.desktop']),
              ('share/metainfo', ['data/slingshot.appdata.xml']),
              ('share/pixmaps', ['data/slingshot.xpm'])]

setup(name='slingshot',
      version='0.9',
      description='Simple 2D shooting strategy game set in space, with gravity',
      author='See README',
      license='GNU General Public License version 2, or (at your option) ' +\
              'any later version',
      scripts=['src/bin/slingshot'],
      packages=['slingshot'],
      package_data={'slingshot':['data/*.png',
                                 'data/*.ttf',
                                 'data/*.ogg']},
      package_dir={'slingshot':'src/slingshot'},
      data_files=data_files,
      python_requires='>=3.8',
      install_requires=['pygame>=2.0.0'],
)
