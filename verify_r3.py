#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Round 3 verification: egypt removal / single-label set / capitals declutter
import os, json

os.environ['PLAYWRIGHT_BROWSERS_PATH'] = '/home/user/.cache/ms-playwright'
from playwright.sync_api import sync_playwright

BASE = '/home/user/Doubao/chats/38456887599164162/历史地球仪'
URL = 'file://' + BASE + '/历史地球仪.html'
OUT = os.path.join(BASE, '自检', 'r3')
os.makedirs(OUT, exist_ok=True)
REPORT = {}

def rec(k, v):
    REPORT[k] = v
    print(f'[{k}] {v}')

TILE_HOSTS = ('arcgisonline.com', 'openstreetmap.org', 'cartodb.com', 'basemaps.cartocdn.com', 'tile.openstreetmap')

with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--ignore-certificate-errors'])
    pg = b.new_page(viewport={'width': 1440, 'height': 900}, ignore_https_errors=True)
    errs = []
    pg.on('pageerror', lambda e: errs.append('PAGEERR: ' + str(e)))
    pg.on('console', lambda m: errs.append('CON-' + m.type + ': ' + m.text) if m.type in ('error',) else None)

    def block(route):
        route.abort() if any(h in route.request.url for h in TILE_HOSTS) else route.continue_()
    pg.route('**/*', block)

    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_timeout(4500)

    # 封面政權數 152
    meta = pg.evaluate("document.querySelector('#cover .meta').textContent")
    rec('cover_meta', meta)
    rec('cover_count_152', '152 政权' in meta)

    pg.click('#bStart')
    pg.wait_for_timeout(2600)

    # ---------- 修復① 舊 egypt 移除（數據層） ----------
    d = pg.evaluate("""() => {
      const ids = DATA.ACTORS.map(a => a.id);
      return {
        old_egypt: ids.filter(id => id === 'egypt').length,
        egypt_segs: ids.filter(id => /^egypt_(mid|new|late)$/.test(id)),
        egypt_named: DATA.ACTORS.filter(a => a.name === '古埃及').length,
        wcaps_ok: ['egypt_mid', 'egypt_new', 'egypt_late'].every(id => WCAPS[id])
      };
    }""")
    rec('egypt_data', json.dumps(d, ensure_ascii=False))
    rec('egypt_fix_ok', d['old_egypt'] == 0 and d['egypt_named'] == 0 and len(d['egypt_segs']) == 3 and d['wcaps_ok'])

    # ---------- fillText 計數儀表（每幀同名文本出現次數） ----------
    pg.evaluate("""() => {
      window.__txtN = {};
      const orig = CanvasRenderingContext2D.prototype.fillText;
      CanvasRenderingContext2D.prototype.fillText = function(t, ...a) {
        window.__txtN[t] = (window.__txtN[t] || 0) + 1;
        return orig.call(this, t, ...a);
      };
      return true;
    }""")

    def txt_counts(names, wait=600):
        pg.evaluate('window.__txtN = {}')
        pg.wait_for_timeout(wait)
        return pg.evaluate("""(names) => {
          const n = window.__txtN || {};
          const out = {};
          for (const t of names) out[t] = n[t] || 0;
          return out;
        }""", names)

    # ---------- r3_01: 1260 平面地圖單一套標籤 + 安全區回歸 ----------
    pg.click('#bFlat')
    pg.wait_for_timeout(1500)
    for _ in range(2):
        try:
            pg.click('#bClose', timeout=2500)
        except Exception:
            break
        pg.wait_for_timeout(300)
    pg.evaluate('setYear(1260)')
    pg.wait_for_timeout(500)
    try:
        pg.click('#bClose', timeout=2000)
    except Exception:
        pass
    pg.evaluate('setView(102.5, 19.0, 3.8)')
    pg.wait_for_timeout(1000)

    c1260 = txt_counts(['东罗马·拜占庭', '蒙古帝国', '马穆鲁克苏丹国', '埃塞俄比亚', '镰仓幕府', '丝绸之路'])
    rec('label_counts_1260', json.dumps(c1260, ensure_ascii=False))
    silk = c1260.get('丝绸之路', 0)
    single_ok = silk > 0 and all(abs(c1260[t] - silk) <= max(1, silk * 0.3) for t in ['东罗马·拜占庭', '蒙古帝国', '马穆鲁克苏丹国', '埃塞俄比亚', '镰仓幕府'])
    rec('single_label_set_1260', single_ok)

    posA = pg.evaluate("() => ({x: Px(102.5), y: Py(47.0), H: flatCv.height})")
    hitsA = pg.evaluate("""() => {
      const d = flatCv.getContext('2d').getImageData(708, %d-12, 24, 24).data;
      let n = 0;
      for (let i = 0; i < d.length; i += 4) if (d[i]===79 && d[i+1]===158 && d[i+2]===122) n++;
      return n;
    }""" % int(posA['y']))
    pg.screenshot(path=os.path.join(OUT, 'r3_01_flat_map_1260.png'))
    rec('safezone_star_A', hitsA)

    # -1300 美索不達米亞/印度河文明 單一套
    pg.evaluate('setYear(-1300)')
    pg.wait_for_timeout(500)
    try:
        pg.click('#bClose', timeout=2000)
    except Exception:
        pass
    pg.evaluate('setView(55.0, 28.0, 3.8)')
    pg.wait_for_timeout(800)
    c1300 = txt_counts(['美索不达米亚', '印度河文明', '古埃及·新王国'])
    rec('label_counts_-1300', json.dumps(c1300, ensure_ascii=False))
    vals = list(c1300.values())
    single_ok2 = len(vals) == 3 and all(v > 0 for v in vals) and max(vals) - min(vals) <= max(1, max(vals) * 0.3)
    rec('single_label_set_-1300', single_ok2)
    pg.screenshot(path=os.path.join(OUT, 'r3_02_flat_map_bc1300.png'))

    # ---------- r3_02: 甘特圖非洲泳道無舊埃及 ----------
    pg.evaluate('setYear(1260)')
    pg.click('#bCompare')
    pg.wait_for_timeout(1600)
    chart = pg.evaluate("""() => {
      const svg = document.getElementById('swimlaneSvg');
      const body = document.getElementById('chartBody');
      const bars = Array.from(svg.querySelectorAll('.gantt-bar'));
      const oldEgypt = bars.filter(g => g.dataset.name === '古埃及').length;
      const segs = bars.filter(g => (g.dataset.name || '').startsWith('古埃及·')).map(g => g.dataset.name);
      const lanes = Array.from(svg.querySelectorAll('text')).filter(t => t.getAttribute('fill') === '#e8c268').map(t => t.textContent);
      let overflow = 0;
      bars.forEach(g => {
        const r = g.querySelector('rect'); const t = g.querySelector('text');
        if (!r || !t) return;
        const rb = r.getBBox(), tb = t.getBBox();
        if (tb.x + tb.width > rb.x + rb.width + 2) overflow++;
      });
      return {svgH: Number(svg.getAttribute('height')), bodyH: body.clientHeight, oldEgypt, segs, lanes,
              bars: bars.length, overflow, scroll: body.scrollHeight > body.clientHeight + 1};
    }""")
    rec('swimlane_r3', json.dumps(chart, ensure_ascii=False))
    rec('swimlane_egypt_fix_ok', chart['oldEgypt'] == 0 and len(chart['segs']) == 3)
    rec('swimlane_regression_ok', chart['svgH'] <= chart['bodyH'] and not chart['scroll'] and chart['overflow'] == 0 and len(chart['lanes']) == 5)
    pg.screenshot(path=os.path.join(OUT, 'r3_03_swimlane_clean.png'))

    # ---------- r3_03: 古都低縮放碰撞避讓 ----------
    pg.click('#bCloseChart')
    pg.wait_for_timeout(500)
    pg.click('#bFlat')
    pg.wait_for_timeout(1200)
    pg.evaluate('setYear(2026)')
    pg.wait_for_timeout(400)
    try:
        pg.click('#bClose', timeout=2000)
    except Exception:
        pass
    pg.evaluate('setView(105.0, 35.0, 3.8)')
    pg.wait_for_timeout(900)

    sim = pg.evaluate("""() => {
      const showAll = FV.z > 5.8;
      const placed = [];
      const res = [];
      for (const c of DATA.CAPS) {
        const x = Px(c[1]), y = Py(c[2]);
        if (x < -60 || y < -60 || x > innerWidth + 60 || y > innerHeight + 60) { res.push([c[0], 'offscreen']); continue; }
        let clash = false;
        if (!showAll) for (const s of placed) { const dx = s[0]-x, dy = s[1]-y; if (dx*dx + dy*dy < 84*84) { clash = true; break; } }
        if (clash) { res.push([c[0], 'skipped']); continue; }
        placed.push([x, y]);
        res.push([c[0], 'drawn']);
      }
      return res;
    }""")
    drawn_low = [r[0] for r in sim if r[1] == 'drawn']
    rec('capitals_low_zoom', json.dumps(sim, ensure_ascii=False))

    cap_names = pg.evaluate("DATA.CAPS.map(c=>c[0])")
    cnt_low = txt_counts(cap_names, 700)
    rec('capital_text_counts_low', json.dumps(cnt_low, ensure_ascii=False))
    low_ok = all(cnt_low[n] == 0 for n in cap_names if n not in drawn_low) and all(cnt_low[n] > 0 for n in drawn_low)
    rec('capitals_low_ok', low_ok)

    # 高縮放全部顯示（程式化驗證，不另出圖）
    pg.evaluate('setView(110.0, 33.0, 5.9)')
    pg.wait_for_timeout(800)
    sim_hi = pg.evaluate("""() => {
      const res = [];
      for (const c of DATA.CAPS) {
        const x = Px(c[1]), y = Py(c[2]);
        res.push([c[0], (x < -60 || y < -60 || x > innerWidth + 60 || y > innerHeight + 60) ? 'offscreen' : 'drawn']);
      }
      return res;
    }""")
    cnt_hi = txt_counts(cap_names, 700)
    rec('capital_text_counts_high', json.dumps(cnt_hi, ensure_ascii=False))
    on_screen_hi = [r[0] for r in sim_hi if r[1] == 'drawn']
    rec('capitals_high_ok', all(cnt_hi[n] > 0 for n in on_screen_hi) and len(on_screen_hi) == 12)

    rec('js_errors', errs[:10] if errs else 'none')
    b.close()

io_json = open(os.path.join(OUT, 'verify_r3_report.json'), 'w', encoding='utf-8')
io_json.write(json.dumps(REPORT, ensure_ascii=False, indent=2))
print('done')
