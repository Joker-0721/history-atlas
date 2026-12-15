// Round 2 Chart Upgrade: Collision-Free Compact Swimlane + Current Year Playhead + Hover Tooltip
(function initVisualUpgradesR2() {
  if (typeof DATA === 'undefined' || !DATA.ACTORS) return;
  const MIN_Y = -2100, MAX_Y = 2026;

  // 1. 時間軸「全球政權密度」微光面積圖 (Sparkline)
  const tl = document.getElementById('tl');
  if (tl && !document.getElementById('tlSpark')) {
    const spark = document.createElement('canvas');
    spark.id = 'tlSpark';
    tl.prepend(spark);

    function drawSparkline() {
      const rect = tl.getBoundingClientRect();
      const dpr = window.devicePixelRatio || 1;
      spark.width = rect.width * dpr;
      spark.height = rect.height * dpr;
      const ctx = spark.getContext('2d');
      ctx.scale(dpr, dpr);

      const bins = 120;
      const counts = new Array(bins).fill(0);
      for (let i = 0; i < bins; i++) {
        const y = MIN_Y + (i / (bins - 1)) * (MAX_Y - MIN_Y);
        counts[i] = DATA.ACTORS.filter(a => a.from <= y && a.to >= y).length;
      }
      const maxC = Math.max(...counts, 1);
      const grad = ctx.createLinearGradient(0, 0, 0, rect.height);
      grad.addColorStop(0, 'rgba(232, 194, 104, 0.42)');
      grad.addColorStop(1, 'rgba(232, 194, 104, 0.0)');

      ctx.beginPath();
      ctx.moveTo(0, rect.height);
      counts.forEach((c, i) => {
        const x = (i / (bins - 1)) * rect.width;
        const h = (c / maxC) * (rect.height - 14);
        ctx.lineTo(x, rect.height - h - 4);
      });
      ctx.lineTo(rect.width, rect.height);
      ctx.closePath();
      ctx.fillStyle = grad;
      ctx.fill();
    }
    drawSparkline();
    window.addEventListener('resize', drawSparkline);
  }

  // 2. 懸浮 Tooltip 節點
  let tip = document.getElementById('ganttTip');
  if (!tip) {
    tip = document.createElement('div');
    tip.id = 'ganttTip';
    document.body.appendChild(tip);
  }

  function classifyRegion(actor) {
    if (actor.cn) return '中国通史';
    const id = actor.id || '';
    if (/egypt|ptolemaic|carthage|fatimid|ayyubid|mamluk|mali|ghana|songhai|ethiopia/.test(id)) return '非洲文明';
    if (/maya|inca|aztec|usa|brazil|argentina/.test(id)) return '美洲文明';
    if (/greece|macedon|rome|wrome|byz|prussia|germany|portugal|spain|france|uk|sweden|dutch|netherlands|plc|hre|venice|kalmar|papacy|denmark|florence|milan|naples|italy/.test(id)) return '欧洲文明';
    return '亚太与中东';
  }

  function fmtYr(y) {
    return y < 0 ? `前${-y}` : `${y}`;
  }

  // 按寬度截斷文字，防止溢出相鄰 bar
  function fitLabel(name, barW) {
    if (barW < 22) return '';
    const charW = 9.2;
    const maxChars = Math.floor((barW - 6) / charW);
    if (maxChars <= 0) return '';
    if (name.length <= maxChars) return name;
    if (maxChars === 1) return name.slice(0, 1);
    return name.slice(0, maxChars - 1) + '…';
  }

  function getCurrentYear() {
    if (typeof window.curYear === 'number') return window.curYear;
    const el = document.getElementById('yearNum');
    if (!el) return -2100;
    const raw = el.textContent || '';
    const num = parseInt(raw.replace(/[^0-9-]/g, ''), 10);
    if (isNaN(num)) return -2100;
    const sub = document.getElementById('yearSub')?.textContent || '';
    return sub.includes('公元前') ? -Math.abs(num) : num;
  }

  const lanes = ['中国通史', '欧洲文明', '亚太与中东', '非洲文明', '美洲文明'];
  const modal = document.getElementById('chartModal');
  const svg = document.getElementById('swimlaneSvg');

  function renderSwimlane() {
    if (!svg) return;
    const W = 1220, padL = 96, padR = 20, padT = 18, rowH = 13, barH = 11, laneGap = 5, lanePad = 4; /* R2 微調: 41 軌 × 13px 確保 900px 單屏 */
    const xOf = y => padL + ((y - MIN_Y) / (MAX_Y - MIN_Y)) * (W - padL - padR);
    let yCursor = padT;
    let bodyMarkup = '';

    lanes.forEach(laneName => {
      const items = DATA.ACTORS
        .filter(a => classifyRegion(a) === laneName)
        .sort((a, b) => a.from - b.from || (b.to - b.from) - (a.to - a.from));

      // 按像素間距排軌（確保相鄰 bar 之間至少有 4px 縫隙，絕不碰撞）
      const tracks = []; // each track stores last x2 pixel
      const placedItems = [];
      items.forEach(a => {
        const x1 = xOf(a.from);
        const x2 = Math.max(xOf(a.to), x1 + 6);
        let tIdx = tracks.findIndex(lastX2 => lastX2 + 4 <= x1);
        if (tIdx === -1) {
          tIdx = tracks.length;
          tracks.push(x2);
        } else {
          tracks[tIdx] = x2;
        }
        placedItems.push({ a, x1, x2, tIdx });
      });

      const laneH = Math.max(tracks.length, 1) * rowH + lanePad * 2;
      bodyMarkup += `<rect x="0" y="${yCursor}" width="${W}" height="${laneH}" fill="rgba(255,255,255,0.025)" rx="6"/>`;
      bodyMarkup += `<text x="10" y="${yCursor + laneH / 2 + 4}" fill="#e8c268" font-size="12" font-weight="700" font-family="Noto Serif SC, serif">${laneName}</text>`;

      placedItems.forEach(({ a, x1, x2, tIdx }) => {
        const y = yCursor + lanePad + tIdx * rowH;
        const w = x2 - x1;
        const label = fitLabel(a.name, w);
        const yrs = `${fmtYr(a.from)} — ${fmtYr(a.to)} 年`;
        const dur = Math.max(1, a.to - a.from);
        bodyMarkup += `
          <g class="gantt-bar" data-year="${a.from}" data-name="${a.name}" data-yrs="${yrs}" data-dur="${dur}" style="cursor:pointer">
            <rect x="${x1.toFixed(1)}" y="${y}" width="${w.toFixed(1)}" height="${barH}" rx="3" fill="${a.color}" fill-opacity="0.86" stroke="rgba(255,255,255,0.2)" stroke-width="0.6"/>
            ${label ? `<text x="${(x1 + 3.5).toFixed(1)}" y="${y + 9.5}" fill="#fff" font-size="9.2" style="pointer-events:none">${label}</text>` : ''}
          </g>`;
      });

      yCursor += laneH + laneGap;
    });

    const totalH = yCursor + 8;

    // 世紀參考線
    let gridMarkup = '';
    for (let yr = -2000; yr <= 2000; yr += 500) {
      const x = xOf(yr);
      const label = yr < 0 ? `${-yr} BCE` : (yr === 0 ? '1 CE' : `${yr}`);
      gridMarkup += `<line x1="${x}" y1="${padT - 6}" x2="${x}" y2="${totalH - 6}" stroke="rgba(232,194,104,0.13)" stroke-dasharray="3 4"/>`;
      gridMarkup += `<text x="${x}" y="15" fill="#9aa8be" font-size="10.5" text-anchor="middle" font-family="Cinzel, serif">${label}</text>`;
    }

    // 當前年份金色垂直指示線
    const curY = getCurrentYear();
    const curX = xOf(curY);
    const playheadMarkup = `
      <line x1="${curX}" y1="${padT - 6}" x2="${curX}" y2="${totalH - 6}" stroke="#ffd98a" stroke-width="1.5" stroke-dasharray="4 2"/>
      <circle cx="${curX}" cy="${padT - 6}" r="3.5" fill="#ffd98a"/>
    `;

    svg.setAttribute('viewBox', `0 0 ${W} ${totalH}`);
    svg.setAttribute('height', totalH);
    svg.innerHTML = gridMarkup + bodyMarkup + playheadMarkup;

    svg.querySelectorAll('.gantt-bar').forEach(el => {
      el.addEventListener('mouseenter', e => {
        tip.innerHTML = `<b>${el.dataset.name}</b>${el.dataset.yrs}（历时 ${el.dataset.dur} 年）· 点击跳转`;
        tip.classList.add('show');
      });
      el.addEventListener('mousemove', e => {
        tip.style.left = Math.min(e.clientX + 14, window.innerWidth - 220) + 'px';
        tip.style.top = Math.max(e.clientY - 46, 12) + 'px';
      });
      el.addEventListener('mouseleave', () => tip.classList.remove('show'));
      el.addEventListener('click', () => {
        tip.classList.remove('show');
        const yr = Number(el.dataset.year);
        if (typeof window.setYear === 'function') window.setYear(yr);
        modal.classList.remove('open');
      });
    });
  }

  document.getElementById('bCompare')?.addEventListener('click', () => {
    renderSwimlane();
    modal?.classList.add('open');
  });
  document.getElementById('bCloseChart')?.addEventListener('click', () => {
    tip.classList.remove('show');
    modal?.classList.remove('open');
  });
})();
