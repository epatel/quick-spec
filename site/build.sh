#!/bin/sh
# Puts the site together in _site/, from the page and the language files. Run from anywhere.
set -eu
cd "$(dirname "$0")/.."
rm -rf _site
mkdir -p _site/qspec
cp -R LICENSE QSPEC.md WORKING.md ext lenses _site/qspec/
draft=$(sed -n '1s/^# QSpec, //p' QSPEC.md)
[ -n "$draft" ]
sed "s/{{draft}}/$draft/" site/index.html >_site/index.html
cp site/setup.md site/board.png _site/
COPYFILE_DISABLE=1 tar -czf _site/qspec.tar.gz -C _site qspec
echo "_site: $draft, $(find _site/qspec -type f | wc -l | tr -d ' ') language files"
