#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Round 2 verification: 4 screenshots + programmatic asserts
import os, time, json

os.environ['PLAYWRIGHT_BROWSERS_PATH'] = '/home/user/.cache/ms-playwright'
from playwright.sync_api import sync_playwright

BASE = '/home/user/Doubao/chats/38456887599164162/历史地球仪'
URL = 'file://' + BASE + '/历史地球仪.html'
OUT = os.path.join(BASE, '自检', 'r2')
os.makedirs(OUT, exist_ok=True)

REPORT = {}

def rec(k, v):
    REPORT[k] = v
    print(f'[{k}] {v}')

with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--ignore-certificate-errors'])
    pg = b.new_page(viewport={'width': 1440, 'height': 900}, ignore_https_errors=True)
    errs = []
    pg.on('pageerror', lambda e: errs.append('PAGEERR: ' + str(e)))
    pg.on('console', lambda m: errs.append('CON-' + m.type + ': ' + m.text) if m.type in ('error',) else None)

    # 攔截地圖瓦片請求，防止 flatCv 被跨域圖像污染（getImageData 用）
    TILE_HOSTS = ('arcgisonline.com', 'openstreetmap.org', 'cartodb.com', 'basemaps.cartocdn.com', 'tile.openstreetmap')
    def block_route(route):
        if any(h in route.request.url for h in TILE_HOSTS):
            route.abort()
        else:
            route.continue_()
    pg.route('**/*', block_route)

    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_timeout(4500)

    # ---------- r2_01 封面 ----------
    hud = pg.evaluate("""() => {
      const ids = ['topbar','yearBig','legend','tlWrap','notice','hint'];
      const out = {};
      for (const id of ids) out[id + '_opacity'] = getComputedStyle(document.getElementById(id)).opacity;
      out.cover = getComputedStyle(document.getElementById('cover')).opacity;
      out.meta = document.querySelector('#cover .meta').textContent;
      out.notice_txt = document.getElementById('notice').textContent;
      out.title = document.title;
      return out;
    }""")
    rec('cover_hud_opacity', json.dumps(hud, ensure_ascii=False))
    ok_cover = all(hud[k + '_opacity'] == '0' for k in ['topbar','yearBig','legend','tlWrap','notice','hint']) and hud['cover'] == '1'
    rec('cover_clean', ok_cover)
    rec('cover_v10_copy', 'v1.0 · 世界与中国通史' in hud['meta'] and '153 政权 · 五大洲全景' in hud['notice_txt'])
    pg.screenshot(path=os.path.join(OUT, 'r2_01_cover.png'))

    pg.click('#bStart')
    pg.wait_for_timeout(2600)

    # ---------- r2_02 平面地圖安全區 ----------
    pg.click('#bFlat')
    pg.wait_for_timeout(1500)
    try:
        pg.click('#bClose', timeout=3000)
    except Exception:
        pass
    pg.evaluate('setYear(1260)')   # 蒙古帝国 active
    pg.wait_for_timeout(600)
    try:
        pg.click('#bClose', timeout=3000)
    except Exception:
        pass
    pg.wait_for_timeout(300)

    # 配 A：label 落喺安全區（76 < y < H-96），應畫出
    pg.evaluate('setView(102.5, 19.0, 3.8)')
    pg.wait_for_timeout(700)
    posA = pg.evaluate("""() => ({x: Px(102.5), y: Py(47.0), z: FV.z, H: flatCv.height, W: flatCv.width})""")
    rec('safezone_posA', json.dumps(posA))
    pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(OUT, 'r2_02_flat_map_safezone.png'))
    hitsA = pg.evaluate("""() => {
      const d = flatCv.getContext('2d').getImageData(708, %d-12, 24, 24).data;
      let n = 0;
      for (let i = 0; i < d.length; i += 4) if (d[i]===79 && d[i+1]===158 && d[i+2]===122) n++;
      return n;
    }""" % int(posA['y']))
    rec('safezone_star_pixels_A(expect>0)', hitsA)

    # 配 B：label 位置喺頂欄區（y<76），安全區過濾應跳過 → 星形像素為 0
    pg.evaluate('setView(102.5, 12.0, 3.8)')
    pg.wait_for_timeout(700)
    posB = pg.evaluate("""() => ({x: Px(102.5), y: Py(47.0)})""")
    rec('safezone_posB_y', posB['y'])
    hitsB = pg.evaluate("""() => {
      const d = flatCv.getContext('2d').getImageData(708, %d-12, 24, 24).data;
      let n = 0;
      for (let i = 0; i < d.length; i += 4) if (d[i]===79 && d[i+1]===158 && d[i+2]===122) n++;
      return n;
    }""" % int(posB['y']))
    rec('safezone_star_pixels_B(expect=0)', hitsB)
    rec('safezone_filter_ok', hitsA > 0 and hitsB == 0 and 76 < posA['y'] < posA['H'] - 96)

    # ---------- r2_03 甘特圖緊湊版 ----------
    pg.evaluate('setYear(1260)')
    pg.click('#bCompare')
    pg.wait_for_timeout(1600)
    chart = pg.evaluate("""() => {
      const svg = document.getElementById('swimlaneSvg');
      const body = document.getElementById('chartBody');
      const lanes = Array.from(svg.querySelectorAll('text')).filter(t => t.getAttribute('fill')==='#e8c268').map(t => t.textContent);
      const playhead = Array.from(svg.querySelectorAll('line')).filter(l => l.getAttribute('stroke')==='#ffd98a').length;
      const bars = svg.querySelectorAll('.gantt-bar').length;
      let overflow = 0;
      svg.querySelectorAll('.gantt-bar').forEach(g => {
        const r = g.querySelector('rect'); const t = g.querySelector('text');
        if (!r || !t) return;
        const rb = r.getBBox(), tb = t.getBBox();
        if (tb.x + tb.width > rb.x + rb.width + 2) overflow++;
      });
      return {svgH: Number(svg.getAttribute('height')), bodyH: body.clientHeight,
              lanes, playhead, bars, overflow, scroll: body.scrollHeight > body.clientHeight + 1};
    }""")
    rec('swimlane_chart', json.dumps(chart, ensure_ascii=False))
    rec('swimlane_single_screen', chart['svgH'] <= chart['bodyH'] and not chart['scroll'])
    rec('swimlane_playhead_gold', chart['playhead'] >= 1)
    rec('swimlane_label_overflow', chart['overflow'])
    pg.screenshot(path=os.path.join(OUT, 'r2_03_swimlane_compact.png'))

    # ---------- r2_04 事件卡 ----------
    pg.click('#bCloseChart')
    pg.wait_for_timeout(600)
    pg.evaluate('setYear(-1300)')
    pg.wait_for_timeout(2000)
    panel = pg.evaluate("""() => {
      const p = document.getElementById('panel');
      const ps = getComputedStyle(p);
      const cv = document.getElementById('animCv');
      let nonblank = 0;
      try {
        const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data;
        for (let i = 3; i < d.length; i += 4) if (d[i] !== 0) nonblank++;
      } catch (e) {}
      return {visible: ps.display !== 'none' && ps.opacity === '1', rect: p.getBoundingClientRect().toJSON(),
              pTitle: document.getElementById('pTitle').textContent, animNonBlank: nonblank};
    }""")
    rec('event_panel', json.dumps(panel, ensure_ascii=False))
    rec('event_panel_ok', panel['visible'] and panel['animNonBlank'] > 0)
    pg.screenshot(path=os.path.join(OUT, 'r2_04_event_panel.png'))

    rec('js_errors', errs[:10] if errs else 'none')
    b.close()

io_json = open(os.path.join(OUT, 'verify_r2_report.json'), 'w', encoding='utf-8')
io_json.write(json.dumps(REPORT, ensure_ascii=False, indent=2))
print('REPORT:', json.dumps(REPORT, ensure_ascii=False))
print('done')
