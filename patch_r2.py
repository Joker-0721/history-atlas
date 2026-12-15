#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Round 2 patch: inject r2 css/js into index.src.html (replace r1 js), safe-zone filter, v1.0 copy
import io

BASE = '/home/user/Doubao/chats/38456887599164162/历史地球仪'
src = io.open(BASE + '/index.src.html', encoding='utf-8').read()
css = io.open(BASE + '/visual_upgrade_r2.css', encoding='utf-8').read().rstrip('\n')
js  = io.open(BASE + '/swimlane_chart_r2.js', encoding='utf-8').read().rstrip('\n')

assert 'Round 2 Visual Upgrade' not in src, 'r2 css already injected'
assert 'initVisualUpgradesR2' not in src, 'r2 js already injected'

# 1. append r2 css before </style> (keep r1 css)
i = src.rfind('</style>')
assert i != -1
src = src[:i] + css + '\n\n' + src[i:]

# 2. replace r1 js block (from its marker to the final </script>) with r2 js
marker = '// Round 1 Chart Upgrade'
j = src.find(marker)
assert j != -1, 'r1 js marker not found'
k = src.rfind('</script>')
assert k > j
src = src[:j] + js + '\n' + src[k:]

# 3. safe-zone filter in drawWorldLabels (flat-map world star-name labels)
old_fn = """function drawWorldLabels(ctx){
 const showName=FV.z>3.4;
 ctx.font="11px sans-serif";ctx.textAlign="left";ctx.textBaseline="alphabetic";"""
new_fn = """function drawWorldLabels(ctx){
 const showName=FV.z>3.4;
 const H=flatCv.height;
 ctx.font="11px sans-serif";ctx.textAlign="left";ctx.textBaseline="alphabetic";"""
assert old_fn in src, 'drawWorldLabels head not found'
src = src.replace(old_fn, new_fn, 1)

old_line = "  if(x<-60||y<-60||x>innerWidth+60||y>innerHeight+60)continue;\n  ctx.fillStyle=a.color;starPath(ctx,x,y,6,3);ctx.fill();"
new_line = "  if(x<-60||y<-60||x>innerWidth+60||y>innerHeight+60)continue;\n  if(y<76||y>H-96)continue; /* R2 safe-zone: 顶栏/底部控制防遮挡 */\n  ctx.fillStyle=a.color;starPath(ctx,x,y,6,3);ctx.fill();"
assert old_line in src, 'drawWorldLabels guard line not found'
src = src.replace(old_line, new_line, 1)

# 4. v1.0 cover copy (title / notice bottom-right / cover meta)
t_old = '<title>历史地球仪 · History Atlas（v0.2 · 中国通史）</title>'
t_new = '<title>历史地球仪 · History Atlas（v1.0 · 世界与中国通史）</title>'
assert t_old in src
src = src.replace(t_old, t_new, 1)

n_old = '本页为参赛作品 v0.2 演示。'
n_new = '本页为参赛作品 v1.0 · 世界与中国通史 · 公元前 2100 — 2026 年（153 政权 · 五大洲全景）。'
assert n_old in src
src = src.replace(n_old, n_new, 1)

m_old = '演示 v0.2 · 中国通史 · 公元前 2100 — 2026 年 · 从夏朝到今天'
m_new = '演示 v1.0 · 世界与中国通史 · 公元前 2100 — 2026 年（153 政权 · 五大洲全景）'
assert m_old in src
src = src.replace(m_old, m_new, 1)

io.open(BASE + '/index.src.html', 'w', encoding='utf-8').write(src)
print('patched ok, len =', len(src))
