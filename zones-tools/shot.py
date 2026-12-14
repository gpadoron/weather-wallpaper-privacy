#!/usr/bin/env python3
"""usage: python3 shot.py </abs/path/preview.html> </abs/path/out.png> <viewport-width>"""
import sys, os
if len(sys.argv) != 4:
    print(__doc__); sys.exit(2)
src, png, w = sys.argv[1], sys.argv[2], int(sys.argv[3])
if not os.path.isabs(src) or not os.path.isfile(src):
    print("preview html must be an existing absolute path:", src); sys.exit(2)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch()
    try:
        pg = b.new_page(viewport={'width': w, 'height': 800}); pg.goto('file://' + src); pg.wait_for_timeout(400)
        pg.screenshot(path=png, full_page=True)
    finally:
        b.close()
print("png:", png)
