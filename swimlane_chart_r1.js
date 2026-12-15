// Round 1 Chart Upgrade: Timeline Sparkline + East-West Swimlane Gantt Chart
(function initVisualUpgrades() {
  if (typeof DATA === 'undefined' || !DATA.ACTORS) return;
  const MIN_Y = -2100, MAX_Y = 2026;

  const tl = document.getElementById('tl');
  if (tl) {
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
      grad.addColorStop(0, 'rgba(232, 194, 104, 0.38)');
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

  function classifyRegion(actor) {
    if (actor.cn) return '中国通史';
    const id = actor.id || '';
    if (/egypt|ptolemaic|carthage|fatimid|ayyubid|mamluk|mali|ghana|songhai|ethiopia/.test(id)) return '非洲文明';
    if (/maya|inca|aztec|usa|brazil|argentina/.test(id)) return '美洲文明';
    if (/greece|macedon|rome|wrome|byz|prussia|germany|portugal|spain|france|uk|sweden|dutch|netherlands|plc|hre|venice|kalmar|papacy|denmark|florence|milan|naples|italy/.test(id)) return '欧洲文明';
    return '亚太与中东';
  }

  const lanes = ['中国通史', '欧洲文明', '亚太与中东', '非洲文明', '美洲文明'];
  const modal = document.getElementById('chartModal');
  const svg = document.getElementById('swimlaneSvg');

  function renderSwimlane() {
    if (!svg) return;
    const W = 1100, padL = 104, padR = 24, padT = 32, rowH = 22, laneGap = 18;
    const xOf = y => padL + ((y - MIN_Y) / (MAX_Y - MIN_Y)) * (W - padL - padR);
    let yCursor = padT, markup = '';

    for (let yr = -2000; yr <= 2000; yr += 500) {
      const x = xOf(yr);
      const label = yr < 0 ? `${-yr} BCE` : (yr === 0 ? '1 CE' : `${yr}`);
      markup += `<line x1="${x}" y1="${padT - 8}" x2="${x}" y2="1200" stroke="rgba(232,194,104,0.12)" stroke-dasharray="3 4"/>`;
      markup += `<text x="${x}" y="18" fill="#9aa8be" font-size="11" text-anchor="middle" font-family="Cinzel, serif">${label}</text>`;
    }

    lanes.forEach(laneName => {
      const items = DATA.ACTORS.filter(a => classifyRegion(a) === laneName).sort((a, b) => a.from - b.from);
      const tracks = [];
      items.forEach(a => {
        let placed = tracks.find(t => t[t.length - 1].to < a.from);
        if (!placed) { placed = []; tracks.push(placed); }
        placed.push(a);
      });
      const laneH = Math.max(tracks.length, 1) * rowH + 10;
      markup += `<rect x="0" y="${yCursor}" width="${W}" height="${laneH}" fill="rgba(255,255,255,0.02)" rx="6"/>`;
      markup += `<text x="12" y="${yCursor + 18}" fill="#e8c268" font-size="13" font-weight="700" font-family="Noto Serif SC, serif">${laneName}</text>`;

      tracks.forEach((track, tIdx) => {
        const y = yCursor + 6 + tIdx * rowH;
        track.forEach(a => {
          const x1 = xOf(a.from), x2 = Math.max(xOf(a.to), x1 + 6), w = x2 - x1;
          const yrs = `${a.from < 0 ? '前' + (-a.from) : a.from}—${a.to < 0 ? '前' + (-a.to) : a.to}`;
          markup += `<g class="gantt-bar" data-year="${a.from}" style="cursor:pointer"><title>${a.name} (${yrs}) — 点击跳转</title><rect x="${x1}" y="${y}" width="${w}" height="${rowH - 5}" rx="4" fill="${a.color}" fill-opacity="0.82" stroke="rgba(255,255,255,0.22)" stroke-width="0.7"/>${w > 34 ? `<text x="${x1 + 5}" y="${y + 12}" fill="#fff" font-size="10.5" style="pointer-events:none">${a.name}</text>` : ''}</g>`;
        });
      });
      yCursor += laneH + laneGap;
    });

    svg.setAttribute('viewBox', `0 0 ${W} ${yCursor + 16}`);
    svg.setAttribute('height', yCursor + 16);
    svg.innerHTML = markup;
    svg.querySelectorAll('.gantt-bar').forEach(el => {
      el.addEventListener('click', () => {
        const yr = Number(el.dataset.year);
        if (typeof window.setYear === 'function') window.setYear(yr);
        modal.classList.remove('open');
      });
    });
  }

  document.getElementById('bCompare')?.addEventListener('click', () => { renderSwimlane(); modal?.classList.add('open'); });
  document.getElementById('bCloseChart')?.addEventListener('click', () => { modal?.classList.remove('open'); });
})();
