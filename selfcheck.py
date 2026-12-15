#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 历史地球仪 自检脚本：无头浏览器截图 → 供 AI 目检
import os, time

os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', '/home/user/.cache/ms-playwright')
from playwright.sync_api import sync_playwright

BASE = '/home/user/Doubao/chats/38456887599164162/历史地球仪'
URL = 'file://' + BASE + '/历史地球仪.html'
OUT = os.path.join(BASE, '自检')
os.makedirs(OUT, exist_ok=True)
ts = time.strftime('%Y%m%d_%H%M%S')

DRAG_JS = """
() => {
  const cv = document.querySelector('#globeCv');
  const ev = (type, x, y) => cv.dispatchEvent(new PointerEvent(type, {clientX:x, clientY:y, pointerId:1, bubbles:true}));
  ev('pointerdown', 950, 450);
  for (let i=1; i<=12; i++) ev('pointermove', 950 - i*28, 450);
  ev('pointerup', 600, 450);
  return true;
}
"""

with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--ignore-certificate-errors'])
    pg = b.new_page(viewport={'width': 1440, 'height': 900}, ignore_https_errors=True)
    errs = []
    pg.on('pageerror', lambda e: errs.append('PAGEERR: ' + str(e)))
    pg.on('console', lambda m: errs.append('CON-' + m.type + ': ' + m.text) if m.type in ('error',) else None)

    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_timeout(4500)
    pg.screenshot(path=f'{OUT}/{ts}_1_cover.png')

    pg.click('#bStart')
    pg.wait_for_timeout(3000)
    pg.screenshot(path=f'{OUT}/{ts}_2_globe.png')
    print('rotY before:', pg.evaluate('rotY'))

    pg.evaluate(DRAG_JS)
    pg.wait_for_timeout(1200)
    print('rotY after:', pg.evaluate('rotY'))
    pg.screenshot(path=f'{OUT}/{ts}_3_globe_drag.png')

    pg.evaluate('setYear(-221)')
    pg.wait_for_timeout(800)
    pg.screenshot(path=f'{OUT}/{ts}_4_globe_221.png')

    pg.click('#bFlat')
    pg.wait_for_timeout(1800)
    pg.screenshot(path=f'{OUT}/{ts}_5_flat_china.png')

    pg.evaluate('setYear(220)')
    pg.wait_for_timeout(800)
    pg.screenshot(path=f'{OUT}/{ts}_6_flat_sanguo.png')

    pg.mouse.move(720, 430)
    for _ in range(6):
        pg.mouse.wheel(0, -480)
        pg.wait_for_timeout(140)
    pg.wait_for_timeout(9000)
    pg.screenshot(path=f'{OUT}/{ts}_7_flat_zoom_street.png')

    try:
        pg.click('#bHome', timeout=8000)
    except Exception:
        pg.evaluate("setView(105,35,5.3)")
    pg.wait_for_timeout(1500)
    pg.evaluate('setYear(2026)')
    pg.wait_for_timeout(800)
    pg.screenshot(path=f'{OUT}/{ts}_8_flat_2026.png')

    pg.evaluate('setYear(-1300)')
    pg.wait_for_timeout(1600)
    pg.screenshot(path=f'{OUT}/{ts}_9_event_card.png')

    # ---------- Gemini Round1 验证 5 图 ----------
    R1 = os.path.join(OUT, 'r1')
    os.makedirs(R1, exist_ok=True)
    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_timeout(4200)
    pg.screenshot(path=os.path.join(R1, '01_cover.png'))
    pg.click('#bStart')
    pg.wait_for_timeout(2600)
    pg.screenshot(path=os.path.join(R1, '02_globe_3d.png'))
    pg.click('#bFlat')
    pg.wait_for_timeout(1800)
    pg.screenshot(path=os.path.join(R1, '03_flat_map_sparkline.png'))
    pg.click('#bCompare')
    pg.wait_for_timeout(1600)
    pg.screenshot(path=os.path.join(R1, '04_swimlane_chart.png'))
    pg.click('#bCloseChart')
    pg.wait_for_timeout(600)
    pg.evaluate('setYear(-1300)')
    pg.wait_for_timeout(1600)
    pg.screenshot(path=os.path.join(R1, '05_event_panel.png'))
    print('r1 shots done')

    print('errors:', errs[:10] if errs else 'none')
    b.close()
print('done', ts)
