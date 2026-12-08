import sys
from playwright.sync_api import sync_playwright
src,png,w=sys.argv[1],sys.argv[2],int(sys.argv[3])
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':w,'height':800}); pg.goto('file://'+src); pg.wait_for_timeout(400)
    pg.screenshot(path=png,full_page=True); b.close()
