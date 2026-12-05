import sys,glob,os
from playwright.sync_api import sync_playwright
exe=sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell")))[-1]
src=sys.argv[1]; outdir=sys.argv[2]; n=int(sys.argv[3])
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=exe); pg=b.new_page(viewport={'width':1280,'height':720})
    pg.goto('file://'+src+'?wait#manual'); pg.wait_for_timeout(500)
    for i in range(n):
        pg.evaluate(f"show({i})"); pg.wait_for_timeout(int(sys.argv[4]) if len(sys.argv)>4 else 6500)
        pg.screenshot(path=f"{outdir}/scene{i:02d}.png")
    b.close()
