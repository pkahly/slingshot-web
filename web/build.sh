#!/bin/bash
# Build the web version and copy it to the root of the repository, which GitHub Pages serves.
set -e
cd "$(dirname "$0")/.."

venv=build/venv
app=build/web/slingshot
[ -x $venv/bin/pygbag ] || { python3 -m venv $venv && $venv/bin/pip install -q pygbag==0.9.3; }

rm -rf $app
mkdir -p $app
cp -r src/slingshot $app/
rm -rf $app/slingshot/__pycache__
cp src/bin/slingshot $app/game.py
cp web/main.py $app/
cp src/slingshot/data/icon64x64.png $app/favicon.png

$venv/bin/pygbag --build --no_opt --ume_block 0 --title Slingshot $app

site=$app/build/web
sed -i -e '/<\/head>/{e cat web/head.html' -e '}' $site/index.html
grep -q manifest.json $site/index.html
cp web/manifest.json web/fullscreen.js web/icon-*.png $site/
cp $site/{index.html,favicon.png,slingshot.apk,slingshot.tar.gz,manifest.json,fullscreen.js,icon-*.png} .
