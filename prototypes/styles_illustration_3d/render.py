"""Rendu des versions de test : python3 render.py illu|3d|mix [frames t1,t2,…]"""
import os, sys, subprocess, tempfile, time
sys.path.insert(0, "/home/claude/styles"); sys.path.insert(0, "/home/claude/instagbot")
from srv import start
from playwright.sync_api import sync_playwright
V = sys.argv[1]; FR = sys.argv[2].split(",") if len(sys.argv) > 2 else None
FPS, END = 30, 12.5
start(8765 + {"illu": 1, "3d": 2, "mix": 3}[V])
port = 8765 + {"illu": 1, "3d": 2, "mix": 3}[V]
out = f"/home/claude/styles/out/{V}"; os.makedirs(out, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--disable-web-security"])
    pg = b.new_page(viewport={"width": 1080, "height": 1920})
    logs = []; pg.on("console", lambda m: logs.append(m.text)); pg.on("pageerror", lambda e: logs.append(str(e)))
    pg.goto(f"http://127.0.0.1:{port}/styles/index.html?v={V}")
    try:
        pg.wait_for_function("window.ready || window.err", timeout=60000)
    finally:
        if pg.evaluate("window.err || ''") or logs: print("ERR", pg.evaluate("window.err || ''"), logs[:8])
    ts = [float(x) for x in FR] if FR else [i / FPS for i in range(int(END * FPS))]
    t0 = time.time()
    for i, t in enumerate(ts):
        pg.evaluate(f"setT({t})")
        name = f"{out}/t{t:.2f}.jpg" if FR else f"{out}/f_{i:04d}.jpg"
        pg.screenshot(path=name, type="jpeg", quality=90, clip={"x": 0, "y": 0, "width": 1080, "height": 1920})
    print(V, len(ts), "images", round(time.time() - t0, 1), "s")
    b.close()
