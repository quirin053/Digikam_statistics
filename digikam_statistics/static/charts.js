// Kleine Diagrammbibliothek ohne Abhängigkeiten. Beschriftungen stammen aus der
// Fotosammlung und gelangen nur als Text, nie als HTML ins Dokument.

const SVG = "http://www.w3.org/2000/svg";
export const number = new Intl.NumberFormat("de-DE");
const compact = new Intl.NumberFormat("de-DE", { notation: "compact", maximumFractionDigits: 1 });
export const percent = v => new Intl.NumberFormat("de-DE", { style: "percent", maximumFractionDigits: v && v < .1 ? 1 : 0 }).format(v);

export function h(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value == null || value === false) continue;
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "class") node.className = value;
    else if (key === "style") Object.assign(node.style, value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat().filter(c => c != null && c !== false));
  return node;
}

function s(tag, props = {}, ...children) {
  const node = document.createElementNS(SVG, tag);
  for (const [key, value] of Object.entries(props)) if (value != null) node.setAttribute(key, value);
  node.append(...children.filter(c => c != null));
  return node;
}

// --- Tooltip, per Maus und Tastatur ---

const tooltip = () => document.getElementById("tooltip");

function showTip(tip, x, y) {
  const box = tooltip();
  box.replaceChildren(h("div", { class: "t" }, tip.title), ...tip.rows.map(r =>
    h("div", { class: "v" }, r.color && h("i", { style: { background: r.color } }), h("b", {}, r.value), r.label && h("span", {}, r.label))));
  box.hidden = false;
  const { width, height } = box.getBoundingClientRect();
  box.style.left = `${Math.max(4, Math.min(x + 14, innerWidth - width - 8))}px`;
  box.style.top = `${y + 16 + height > innerHeight ? Math.max(4, y - height - 10) : y + 16}px`;
}

export function hideTip() { tooltip().hidden = true; }

/** marks: [{node, tip, go}] – Pfeiltasten wandern, Enter öffnet. */
function interactive(plot, marks, label) {
  let current = -1;
  const select = i => {
    marks[current]?.node.classList.remove("on");
    current = i;
    marks[i]?.node.classList.add("on");
  };
  plot.tabIndex = 0;
  plot.setAttribute("role", "group");
  plot.setAttribute("aria-label", `${label}. Mit Pfeiltasten durch die Werte gehen.`);
  marks.forEach((mark, i) => {
    const hit = mark.hit ?? mark.node;
    hit.addEventListener("pointermove", e => { select(i); showTip(mark.tip, e.clientX, e.clientY); });
    hit.addEventListener("pointerleave", () => { select(-1); hideTip(); });
    if (mark.go) { mark.node.classList.add("go"); hit.addEventListener("click", mark.go); }
  });
  plot.addEventListener("keydown", e => {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (step && marks.length) {
      e.preventDefault();
      select(current < 0 ? (step > 0 ? 0 : marks.length - 1) : (current + step + marks.length) % marks.length);
      const node = marks[current].node;
      node.scrollIntoView({ block: "nearest", inline: "nearest" });
      const box = node.getBoundingClientRect();
      showTip(marks[current].tip, box.left + box.width / 2, box.top + box.height / 2);
    } else if (e.key === "Enter") marks[current]?.go?.();
    else if (e.key === "Escape") hideTip();
  });
  plot.addEventListener("blur", () => { select(-1); hideTip(); });
}

/** Zeichnet bei Breitenänderung neu. */
function responsive(draw) {
  const plot = h("div", { class: "plot" });
  let last = 0;
  new ResizeObserver(([entry]) => {
    const width = Math.floor(entry.contentRect.width);
    if (width && width !== last) { last = width; plot.replaceChildren(draw(width, plot)); }
  }).observe(plot);
  return plot;
}

function ticks(max) {
  if (max <= 0) return [0, 1];
  const raw = max / 4, power = 10 ** Math.floor(Math.log10(raw));
  const step = Math.max([1, 2, 5, 10].find(f => f * power >= raw) * power, 1);
  const result = [];
  for (let v = 0; v < max + step; v += step) result.push(v);
  return result;
}

/** Zwei Pixel Abstand, bei sehr schmalen Marken anteilig weniger. */
const gap = slot => Math.min(2, slot * .25);

const textWidth = (() => {
  const context = document.createElement("canvas").getContext("2d");
  return text => { context.font = "12px system-ui, sans-serif"; return context.measureText(text).width; };
})();

export const legend = series => h("div", { class: "legend" }, series.map(x =>
  h("span", {}, h("i", { style: { background: x.color } }), x.label)));

// --- Waagerechte Balken ---

export function bars(rows, { label, unit = "Fotos", format = number.format, go, long } = {}) {
  const max = Math.max(...rows.map(r => r.value), 1), marks = [];
  const plot = h("div", { class: `plot bars${long ? " long" : ""}` });
  for (const row of rows) {
    const target = go?.(row);
    const name = target ? h("a", { class: "name", href: target, title: row.label, tabindex: -1 }, row.label)
      : h("span", { class: "name", title: row.label }, row.label);
    // Die Zahl steht am Balkenende; der Platz dafür ist immer reserviert.
    const line = h("div", { class: "row" },
      row.value > 0 && h("div", { class: "fill", style: { width: `calc((100% - 72px) * ${row.value / max})` } }),
      h("span", { class: "num" }, format(row.value)));
    plot.append(name, line);
    marks.push({ node: line, go: target && (() => { location.hash = target.slice(1); }),
      tip: { title: row.label, rows: [{ value: format(row.value), label: unit }, ...(row.extra ?? [])] } });
  }
  interactive(plot, marks, label);
  return plot;
}

// --- Säulen, auch gestapelt ---

export function columns(rows, { label, series, unit = "Fotos", height = 210, go } = {}) {
  series ??= [{ key: "value", label: unit, color: "var(--s1)" }];
  const total = r => series.reduce((sum, x) => sum + (r[x.key] ?? 0), 0);
  const plot = responsive((width, container) => {
    const scale = ticks(Math.max(...rows.map(total)));
    const top = scale.at(-1), big = top >= 10000;
    const show = v => big ? compact.format(v) : number.format(v);
    const left = Math.max(...scale.map(v => textWidth(show(v)))) + 10, base = height - 24;
    const slot = (width - left) / rows.length, thick = Math.min(24, slot - gap(slot));
    const y = v => base - v / top * (base - 14);
    const svg = s("svg", { width, height, "aria-hidden": "true" });
    for (const v of scale) {
      svg.append(s("line", { x1: left, x2: width, y1: y(v), y2: y(v), stroke: v ? "var(--grid)" : "var(--axis)" }),
        s("text", { x: left - 8, y: y(v) + 4, "text-anchor": "end" }, show(v)));
    }
    const every = Math.ceil((Math.max(...rows.map(r => textWidth(r.label))) + 10) / slot);
    const marks = [];
    rows.forEach((row, i) => {
      const x = left + i * slot, group = s("g", { class: "mark" });
      let sum = 0;
      const parts = series.filter(p => row[p.key] > 0);
      parts.forEach((part, k) => {
        const from = y(sum), to = y(sum += row[part.key]);
        const tall = Math.max(from - to - (k ? 2 : 0), 1), last = k === parts.length - 1;
        const r = last ? Math.min(4, tall, thick / 2) : 0, a = x + (slot - thick) / 2, b = to + tall;
        group.append(s("path", { fill: part.color,
          d: `M${a},${b}V${to + r}Q${a},${to} ${a + r},${to}H${a + thick - r}Q${a + thick},${to} ${a + thick},${to + r}V${b}Z` }));
      });
      const hit = s("rect", { x, y: 0, width: slot, height: base, fill: "transparent" });
      svg.append(group, hit);
      if (i % every === 0) svg.append(s("text", { x: x + slot / 2, y: height - 6, "text-anchor": "middle" }, row.label));
      const target = go?.(row);
      marks.push({ node: group, hit, go: target && (() => { location.hash = target.slice(1); }), tip: { title: row.title ?? row.label, rows: series.length === 1
        ? [{ value: number.format(row[series[0].key]), label: unit }]
        : [...series.map(p => ({ value: number.format(row[p.key] ?? 0), label: p.label, color: p.color })),
          { value: number.format(total(row)), label: "gesamt" }] } });
    });
    interactive(container, marks, label);
    return svg;
  });
  return series.length > 1 ? h("div", {}, legend(series), plot) : plot;
}

// --- Fläche für laufende Summen ---

export function area(rows, { label, unit = "Fotos", height = 210 } = {}) {
  return responsive((width, container) => {
    const scale = ticks(Math.max(...rows.map(r => r.value))), top = scale.at(-1);
    const show = v => top >= 10000 ? compact.format(v) : number.format(v);
    const left = Math.max(...scale.map(v => textWidth(show(v)))) + 10, base = height - 24, right = width - 12;
    const x = i => rows.length > 1 ? left + 8 + i * (right - left - 8) / (rows.length - 1) : (left + right) / 2;
    const y = v => base - v / top * (base - 20);
    const svg = s("svg", { width, height, "aria-hidden": "true" });
    for (const v of scale) svg.append(
      s("line", { x1: left, x2: width, y1: y(v), y2: y(v), stroke: v ? "var(--grid)" : "var(--axis)" }),
      s("text", { x: left - 8, y: y(v) + 4, "text-anchor": "end" }, show(v)));
    const line = rows.map((r, i) => `${i ? "L" : "M"}${x(i)},${y(r.value)}`).join("");
    svg.append(s("path", { d: `${line}L${x(rows.length - 1)},${base}L${x(0)},${base}Z`, fill: "var(--s1)", opacity: .1 }),
      s("path", { d: line, fill: "none", stroke: "var(--s1)", "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }));
    const slot = rows.length > 1 ? x(1) - x(0) : right - left, every = Math.ceil(46 / slot), marks = [];
    rows.forEach((row, i) => {
      const last = i === rows.length - 1;
      const dot = s("g", { class: "mark point", opacity: last ? 1 : 0 },
        s("line", { x1: x(i), x2: x(i), y1: 10, y2: base, stroke: "var(--axis)", opacity: last ? 0 : 1 }),
        s("circle", { cx: x(i), cy: y(row.value), r: 4.5, fill: "var(--s1)", stroke: "var(--surface)", "stroke-width": 2 }));
      const hit = s("rect", { x: x(i) - slot / 2, y: 0, width: slot, height: base, fill: "transparent" });
      new MutationObserver(() => { if (!last) dot.setAttribute("opacity", dot.classList.contains("on") ? 1 : 0); })
        .observe(dot, { attributeFilter: ["class"] });
      svg.append(dot, hit);
      if (i % every === 0) svg.append(s("text", { x: x(i), y: height - 6, "text-anchor": "middle" }, row.label));
      if (last) svg.append(s("text", { class: "cap", x: x(i) + 8, y: y(row.value) - 9, "text-anchor": "end" }, number.format(row.value)));
      marks.push({ node: dot, hit, tip: { title: row.label, rows: [{ value: number.format(row.value), label: unit }] } });
    });
    interactive(container, marks, label);
    return svg;
  });
}

// --- Heatmap ---

// Wurzelskala: Fotozahlen sind sehr ungleich verteilt.
const step = (value, max) => value ? Math.max(1, Math.ceil(Math.sqrt(value / max) * 7)) : 0;

export function heatmap({ rows, columns: cols, values }, { label, unit = "Fotos", columnTitle = c => c, rowTitle = r => r, slant, go } = {}) {
  const max = Math.max(...values.flat().filter(v => v != null), 1);
  const plot = responsive((width, container) => {
    const names = Math.min(Math.max(...rows.map(r => textWidth(r))) + 10, width * .35);
    const clip = (text, room) => {
      if (textWidth(text) <= room) return text;
      while (text.length > 1 && textWidth(text + "…") > room) text = text.slice(0, -1);
      return text + "…";
    };
    const head = slant ? 92 : 20, slot = Math.min((width - names - (slant ? 64 : 0)) / cols.length, 64), tall = 24;
    const svg = s("svg", { width, height: head + rows.length * tall, "aria-hidden": "true" });
    const every = slant ? 1 : Math.ceil((Math.max(...cols.map(textWidth)) + 8) / slot), marks = [];
    cols.forEach((c, j) => {
      const x = names + (j + .5) * slot;
      if (j % every === 0) svg.append(slant
        ? s("text", { x: x + 2, y: head - 6, transform: `rotate(-45 ${x + 2} ${head - 6})` }, clip(c, 108))
        : s("text", { x, y: 13, "text-anchor": "middle" }, c));
    });
    rows.forEach((r, i) => {
      svg.append(s("text", { x: names - 8, y: head + i * tall + 16, "text-anchor": "end" }, clip(r, names - 10)));
      cols.forEach((c, j) => {
        const value = values[i][j];
        if (value == null) return;
        const cell = s("rect", { class: "cell mark", x: names + j * slot + 1, y: head + i * tall + 1, rx: 2,
          width: slot - gap(slot), height: tall - 2, fill: `var(--q${step(value, max)})` });
        svg.append(cell);
        const target = go?.(i, j);
        marks.push({ node: cell, go: target && (() => { location.hash = target.slice(1); }),
          tip: { title: `${rowTitle(r)} · ${columnTitle(c)}`, rows: [{ value: number.format(value), label: unit }] } });
      });
    });
    interactive(container, marks, label);
    return svg;
  });
  return h("div", {}, plot, scaleKey(max));
}

const scaleKey = max => h("div", { class: "scale" }, h("span", {}, "0"),
  [0, 1, 2, 3, 4, 5, 6, 7].map(i => h("i", { style: { background: `var(--q${i})` } })), h("span", {}, number.format(max)));

// --- Ein Ganzes in Teilen ---

export function segments(parts, { label, unit = "Gesichter" } = {}) {
  const total = parts.reduce((sum, p) => sum + p.value, 0), marks = [];
  const plot = h("div", { class: "plot segments" });
  for (const part of parts.filter(p => p.value)) {
    const node = h("div", { style: { flex: `${part.value} 1 0`, background: part.color } });
    plot.append(node);
    const text = percent(part.value / total);
    new ResizeObserver(() => {
      const fits = node.clientWidth > textWidth(text) + 22;
      node.textContent = fits ? text : "";
      node.classList.toggle("tight", !fits);
    }).observe(node);
    marks.push({ node, tip: { title: part.label, rows: [{ value: number.format(part.value), label: `${unit} (${text})` }] } });
  }
  interactive(plot, marks, label);
  return h("div", {}, legend(parts), plot);
}

// --- Karte ---

let countries;
const degrees = (v, plus, minus) => `${Math.abs(v).toFixed(1).replace(".", ",")}° ${v < 0 ? minus : plus}`;

export function map(cells, { label } = {}) {
  const box = h("div", {}, h("p", { class: "empty" }, "Karte wird geladen …"));
  (countries ??= fetch("api/countries").then(r => r.json())).then(land => {
    // Ausschnitt um die Fotos, mit Rand und mindestens 8° Breite.
    let west = Math.min(...cells.map(c => c.lon)), east = Math.max(...cells.map(c => c.lon));
    let south = Math.min(...cells.map(c => c.lat)), north = Math.max(...cells.map(c => c.lat));
    const pad = Math.max((east - west) * .06, (north - south) * .06, 4);
    west = Math.max(west - pad, -180); east = Math.min(east + pad, 180);
    south = Math.max(south - pad, -85); north = Math.min(north + pad, 85);
    const max = Math.max(...cells.map(c => c.value));
    box.replaceChildren(responsive((width, container) => {
      const squeeze = Math.cos((south + north) / 2 * Math.PI / 180);
      const height = Math.min(Math.max(width * (north - south) / ((east - west) * squeeze), 260), 560);
      const k = Math.min(width / ((east - west) * squeeze), height / (north - south));
      const x = lon => width / 2 + (lon - (west + east) / 2) * squeeze * k, y = lat => height / 2 - (lat - (south + north) / 2) * k;
      const svg = s("svg", { width, height, viewBox: `0 0 ${width} ${height}`, "aria-hidden": "true" });
      svg.style.overflow = "hidden";
      let d = "";
      for (const [, , polygons] of land) for (const rings of polygons) {
        const xs = rings[0].map(p => x(p[0])), ys = rings[0].map(p => y(p[1]));
        if (Math.max(...xs) < 0 || Math.min(...xs) > width || Math.max(...ys) < 0 || Math.min(...ys) > height) continue;
        for (const ring of rings) d += ring.map((p, i) => `${i ? "L" : "M"}${x(p[0]).toFixed(1)},${y(p[1]).toFixed(1)}`).join("") + "Z";
      }
      svg.append(s("path", { d, fill: "var(--land)", stroke: "var(--coast)", "stroke-width": .8, "fill-rule": "evenodd" }));
      // Benachbarte Zellen je nach Maßstab zusammenfassen (Raster von 9 Pixeln).
      const merged = new Map();
      for (const c of cells) {
        const px = x(c.lon), py = y(c.lat), key = `${Math.round(px / 9)},${Math.round(py / 9)}`;
        const m = merged.get(key) ?? { x: 0, y: 0, value: 0 };
        m.x += px * c.value; m.y += py * c.value; m.value += c.value;
        merged.set(key, m);
      }
      const points = [...merged.values()].sort((a, b) => b.value - a.value), marks = [];
      for (const p of points) {
        const cx = p.x / p.value, cy = p.y / p.value, r = 4 + 14 * Math.sqrt(p.value / Math.max(max, points[0].value));
        const lat = south + (north - south) / 2 + (height / 2 - cy) / k, lon = (west + east) / 2 + (cx - width / 2) / squeeze / k;
        const dot = s("circle", { class: "mark", cx, cy, r, fill: "var(--s1)", "fill-opacity": .65, stroke: "var(--surface)", "stroke-width": 1.5 });
        const hit = s("circle", { cx, cy, r: Math.max(r, 12), fill: "transparent" });
        marks.push({ node: dot, hit, tip: { title: `${degrees(lat, "N", "S")}, ${degrees(lon, "O", "W")}`,
          rows: [{ value: number.format(p.value), label: "Fotos in der Nähe" }] } });
      }
      // Trefferflächen über allen Punkten, die kleinen zuoberst.
      svg.append(...marks.map(m => m.node), ...marks.map(m => m.hit));
      interactive(container, marks, label);
      return svg;
    }));
  }).catch(() => { countries = undefined; box.replaceChildren(h("p", { class: "empty" }, "Die Karte ließ sich nicht laden.")); });
  return box;
}

// --- Tabelle, sortierbar ---

/** cols: [{key, label, format, cell, numeric}] */
export function table(rows, cols, { sortable, tall } = {}) {
  const body = h("tbody");
  let order = null;
  const fill = () => {
    const list = order ? [...rows].sort((a, b) => {
      const x = a[order.key], y = b[order.key];
      if (x == null || y == null) return (x == null) - (y == null);
      return (typeof x === "string" ? x.localeCompare(y, "de") : x - y) * order.sign;
    }) : rows;
    body.replaceChildren(...list.map(r => h("tr", {}, cols.map(c =>
      h("td", { class: c.numeric ? "n" : c.path ? "path" : null }, c.cell ? c.cell(r) : r[c.key] == null ? "–" : c.format ? c.format(r[c.key]) : c.numeric ? number.format(r[c.key]) : r[c.key])))));
  };
  const head = cols.map(c => {
    const cell = h("th", { class: c.numeric ? "n" : null, scope: "col" }, sortable && c.key ? h("button", { type: "button", onclick: () => {
      order = { key: c.key, sign: order?.key === c.key ? -order.sign : c.numeric ? -1 : 1 };
      head.forEach(x => x.removeAttribute("aria-sort"));
      cell.setAttribute("aria-sort", order.sign > 0 ? "ascending" : "descending");
      fill();
    } }, c.label) : c.label);
    return cell;
  });
  fill();
  return h("div", { class: `scroll${tall ? " tall" : ""}` }, h("table", {}, h("thead", {}, h("tr", {}, head)), body));
}
