/* Crosshair tooltip for hand-drawn SVG line charts. Call after the lines are drawn. */
function attachCrosshair(host, svg, tip, { dates, series, X, Y, fmt, plot }) {
  const NS = 'http://www.w3.org/2000/svg';
  const make = (tag, attributes) => {
    const el = document.createElementNS(NS, tag);
    for (const [key, value] of Object.entries(attributes)) el.setAttribute(key, value);
    svg.appendChild(el);
    return el;
  };
  const div = (className, text) => {
    const el = document.createElement('div');
    el.className = className;
    if (text !== undefined) el.textContent = text;
    return el;
  };

  const guide = make('line', { class: 'chart-guide', y1: plot.y, y2: plot.y + plot.h });
  const dots = series.map(s => make('circle', { class: 'chart-dot', r: 3.5, fill: s.color }));
  const overlay = make('rect', { class: 'chart-hit', x: plot.x, y: plot.y, width: plot.w, height: plot.h });

  const hide = () => {
    for (const el of [guide, tip, ...dots]) el.style.display = 'none';
  };
  hide();

  overlay.addEventListener('pointerleave', hide);
  overlay.addEventListener('pointermove', event => {
    if (!dates.length) return;
    const box = svg.getBoundingClientRect();
    const scale = (svg.viewBox.baseVal.width || box.width) / box.width;
    const mouseX = (event.clientX - box.left) * scale;
    let index = 0;
    for (let i = 1; i < dates.length; i++) {
      if (Math.abs(X(i) - mouseX) < Math.abs(X(index) - mouseX)) index = i;
    }
    guide.setAttribute('x1', X(index));
    guide.setAttribute('x2', X(index));
    guide.style.display = '';

    tip.replaceChildren(div('th', dates[index]));
    series.forEach((s, j) => {
      const value = s.pts[index];
      const missing = value === null || value === undefined;
      dots[j].style.display = missing ? 'none' : '';
      if (!missing) {
        dots[j].setAttribute('cx', X(index));
        dots[j].setAttribute('cy', Y(value));
      }
      const row = div('row');
      const swatch = div('sw');
      swatch.style.background = s.color;
      row.append(swatch, div('', s.label), div('vv', missing ? '—' : fmt(value)));
      tip.append(row);
    });
    tip.style.display = 'block';

    const frame = host.getBoundingClientRect();
    let left = event.clientX - frame.left + 14;
    if (left + tip.offsetWidth > frame.width) left = event.clientX - frame.left - tip.offsetWidth - 14;
    tip.style.left = `${Math.max(0, left)}px`;
    tip.style.top = `${event.clientY - frame.top + 14}px`;
  });
}
