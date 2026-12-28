/* Dodging and the clear screen. Uses the page's own $, el, sv, chart, table, nice, M, pct, num, tip, COL, NAME, DASH. D: dodge.json. d: data.json. Call after show(d) has built the page. */
function dodging(d, D) {
  const runs = Object.entries(d.runs).map(([key, r]) => ({ key, name: `${NAME[r.arm]}, run ${r.seed}`, color: COL[r.arm], dash: DASH[r.seed], arm: r.arm, seed: r.seed, sets: D.agents[key] || {} })).filter(r => Object.keys(r.sets).length);
  const LEVELS = [["Zoey", D.zoey], ["random play", D.random]], MARKS = [...new Set(runs.flatMap(r => Object.keys(r.sets)))].map(m => [m, 1e6 * parseInt(m)]).filter(([, x]) => x <= d.check).sort((a, b) => a[1] - b[1]), part = i => s => s.boss.windows[i];
  const box = $("dodge-graphs"), one = x => (100 * x).toFixed(0) + "%", FEW = 20;
  for (const r of runs) { const k = el("span"), c = sv("svg", { viewBox: "0 0 26 12", style: "display:inline-block;width:26px;height:12px;margin-right:7px;vertical-align:middle" }); c.append(sv("line", { x1: 0, x2: 26, y1: 6, y2: 6, stroke: r.color, "stroke-width": 2, "stroke-dasharray": r.dash || "none" }), sv("circle", { cx: 13, cy: 6, r: 4, fill: r.seed === 1 ? r.color : "var(--bg)", stroke: r.color, "stroke-width": 2 })); k.append(c, r.name); $("dodge-key").append(k) }
  /* One point per run and mark, side by side, each with a thin bar from lo to hi. get(set) -> {y, lo, hi, say} or null. */
  function marks(title, note, get, o = {}) {
    const f = el("figure", o.wide ? "wide" : ""), big = o.wide && innerWidth > 700, W = big ? 1000 : 340, H = big ? 320 : 220, L = 46, R = big ? 150 : 106, T = 12, B = 24, lo = o.min ?? 0, hi = o.max ?? 1;
    f.append(el("h3", "", title), el("figcaption", "", note));
    const slot = (W - L - R) / Math.max(1, MARKS.length), step = Math.min(big ? 16 : 7, slot / (runs.length + 1)), X = (m, r) => L + slot * (m + .5) + (r - (runs.length - 1) / 2) * step, Y = y => H - B - (H - B - T) * (Math.min(hi, Math.max(lo, y)) - lo) / (hi - lo);
    const pts = runs.map((r, k) => MARKS.map(([m, frames], i) => r.sets[m] && { x: X(i, k), m, ...get(r.sets[m]) }).filter(p => p && p.y != null)), levels = LEVELS.map(([name, s]) => ({ name, ...get(s) })).filter(l => l.y != null);
    if (!pts.flat().length) { f.append(el("p", "none", "Too few threats in this part.")); box.append(f); return }
    const s = sv("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": title + ". " + runs.map((r, k) => pts[k].length ? `${r.name}: ${one(pts[k].at(-1).y)} at ${pts[k].at(-1).m} frames` : "").filter(Boolean).concat(levels.map(l => `${l.name}: ${one(l.y)}`)).join(". ") });
    for (const v of nice(lo, hi)) s.append(sv("line", { x1: L, x2: W - R, y1: Y(v), y2: Y(v), stroke: "var(--line)" }), sv("text", { x: L - 7, y: Y(v) + 4, "text-anchor": "end" }, one(v)));
    MARKS.forEach(([m], i) => s.append(sv("text", { x: L + slot * (i + .5), y: H - 6, "text-anchor": "middle" }, m + " frames")));
    const at = levels.map(l => Y(l.y));
    if (at.length > 1 && Math.abs(at[0] - at[1]) < 14) { const mid = (at[0] + at[1]) / 2, up = at[0] <= at[1] ? 0 : 1; at[up] = mid - 7; at[1 - up] = mid + 7 }
    levels.forEach((l, i) => { const x = W - R + 5 + 5 * i;
      s.append(sv("line", { x1: L, x2: W - R, y1: Y(l.y), y2: Y(l.y), stroke: "var(--mute)", "stroke-width": 1.5, "stroke-dasharray": "6 4" }), sv("line", { x1: x, x2: x, y1: Y(l.lo), y2: Y(l.hi), stroke: "var(--mute)", "stroke-width": 1.5 }), sv("text", { x: W - R + 16, y: at[i] + 4 }, `${l.name} ${one(l.y)}`)) });
    runs.forEach((r, k) => { const p = pts[k];
      if (p.length > 1) s.append(sv("path", { d: p.map((q, i) => (i ? "L" : "M") + q.x.toFixed(1) + " " + Y(q.y).toFixed(1)).join(""), fill: "none", stroke: r.color, "stroke-width": 2, "stroke-dasharray": r.dash || "none", opacity: .45 }));
      for (const q of p) s.append(sv("line", { x1: q.x, x2: q.x, y1: Y(q.lo), y2: Y(q.hi), stroke: r.color, "stroke-width": 1.5 })) });
    runs.forEach((r, k) => { for (const q of pts[k]) { const c = r.seed === 1 ? sv("circle", { cx: q.x, cy: Y(q.y), r: big ? 5 : 4, fill: r.color, stroke: "var(--bg)", "stroke-width": 2 }) : sv("circle", { cx: q.x, cy: Y(q.y), r: big ? 4 : 3.2, fill: "var(--bg)", stroke: r.color, "stroke-width": 2 }); s.append(c) } });
    s.addEventListener("pointermove", e => { const b = s.getBoundingClientRect(), x = (e.clientX - b.left) / b.width * W, i = Math.max(0, Math.min(MARKS.length - 1, Math.floor((x - L) / slot))), m = MARKS[i][0], line = (c, t) => { const v = el("div"), k = el("i"); k.style.cssText = `display:inline-block;width:12px;height:3px;margin-right:6px;vertical-align:middle;background:${c}`; v.append(k, t); return v };
      tip.replaceChildren(el("b", "", m + " frames"), ...runs.flatMap((r, k) => pts[k].filter(p => p.m === m).map(p => line(r.color, `${r.name}: ${p.say}`))), ...levels.map(l => line("var(--mute)", `${l.name}: ${l.say}`)));
      tip.style.display = "block"; const w = tip.offsetWidth, h = tip.offsetHeight; tip.style.left = Math.max(6, Math.min(innerWidth - w - 6, e.clientX + 14)) + "px"; tip.style.top = Math.max(6, e.clientY - h - 12 < 6 ? Math.min(e.clientY + 16, innerHeight - h - 6) : e.clientY - h - 12) + "px" });
    const hide = () => { tip.style.display = "none" }; s.addEventListener("pointerleave", hide); s.addEventListener("pointercancel", hide);
    f.append(s); box.append(f);
  }
  const dodged = i => s => { const w = part(i)(s); return !w.enough || w.threats < FEW ? { y: null } : { y: w.dodged[0], lo: w.if_all_hit[0], hi: w.if_none_hit[0], say: `${one(w.dodged[0])} of ${w.threats} threats (${one(w.if_all_hit[0])} to ${one(w.if_none_hit[0])}); ${w.hits_per_100[0].toFixed(1)} hits per 100` } };
  const few = `; left out under ${FEW} threats or ${D.few_games} games`;
  marks("Threats dodged at the first boss, 30 to 60 seconds in", "share, with its bounds" + few, dodged(2), { wide: true, min: .2 });
  marks("The first 15 seconds", "few bullets yet" + few, dodged(0), { min: .2 });
  marks("15 to 30 seconds", "share dodged, with its bounds", dodged(1), { min: .2 });
  marks("After 60 seconds", "only games that last so long; share dodged, with its bounds", dodged(3), { min: .2 });
  marks("Enemies shot down before the first boss", "share shot down before they leave; kills by a bomb left out. Thin bars: luck of the games", s => { const e = s.enemies, v = e.shot_down; return { y: v[0], lo: v[1], hi: v[2], say: `${one(v[0])} of ${M(e.down + e.left)} (luck: ${one(v[1])} to ${one(v[2])}); by bombs ${e.bomb}` } }, { wide: true, min: .2, max: 1 });
  /* By place: the two runs of a change as one line, at the newest mark that all of them have. */
  const shared = MARKS.filter(([m]) => runs.every(r => r.sets[m])).at(-1), arms = [...new Set(runs.map(r => r.arm))];
  if (shared) for (const [k, what] of [[1, "Enemies"], [2, "Bullets"]]) {
    const curve = sets => { const by = {}; for (const s of sets) for (const c of s.screen_way.curve) (by[c[0]] ??= []).push(c[k]); return Object.entries(by).filter(([x, v]) => v.length === sets.length && x < 2100).map(([x, v]) => ({ x: +x + 150, y: v.reduce((a, b) => a + b, 0) / v.length })) };
    const series = [...arms.map(a => ({ name: NAME[a], color: COL[a], pts: curve(runs.filter(r => r.arm === a).map(r => r.sets[shared[0]])) })), { name: "Zoey", color: "var(--ink)", pts: curve([D.zoey]) }, { name: "random play", color: "var(--mute)", dash: "2 4", pts: curve([D.random]) }];
    const g = chart(`${what} on the screen`, `mean on the way to the first boss, by place in frames of scrolling; two runs a line, at ${shared[0]} frames`, series, { length: 2100, ticks: 3, at: x => `Place ${x - 150} to ${x + 150}`, fmt: num(1), min: 0 });
    const key = el("div", "key"); key.style.marginTop = "4px"; for (const q of series) { const t = el("span"), c = sv("svg", { viewBox: "0 0 26 4", style: "display:inline-block;width:26px;height:4px;margin-right:7px;vertical-align:middle" }); c.append(sv("line", { x1: 0, x2: 26, y1: 2, y2: 2, stroke: q.color, "stroke-width": 3, "stroke-dasharray": q.dash || "none" })); t.append(c, q.name); key.append(t) }
    g.append(key); box.append(g);
  }
  const power = runs.flatMap(r => Object.values(r.sets).map(s => s.shot_power_at_the_boss.mean)); $("dodge-power").textContent = `level ${D.zoey.shot_power_at_the_boss.mean.toFixed(1)}; the agents here ${Math.min(...power).toFixed(1)} to ${Math.max(...power).toFixed(1)}`;
  const cell = w => w.dodged[0] == null ? "–" : `${one(w.dodged[0])} of ${w.threats} (${one(w.if_all_hit[0])}–${one(w.if_none_hit[0])})`, lost = s => { const l = s.boss.ships_lost, b = s.before.ships_lost, n = k => l[k] + b[k]; return `${n("flown into")} of ${n("threat") + n("at the edge") + n("flown into") + n("unclear")}` };
  const row = (name, mark, s) => [name, mark, ...s.boss.windows.map(cell), cell(s.boss), s.boss.hits_per_100[0].toFixed(1), cell(s.before), one(s.enemies.shot_down[0]), one(s.enemies.with_bombs[0]), s.screen_way.enemies[0].toFixed(1), s.screen_way.bullets[0].toFixed(1), lost(s)];
  $("dodge-table").append(table(["Player", "Frames", "Dodged, 0–15 s", "15–30 s", "30–60 s", "After 60 s", "Whole fight", "Hits per 100 threats, whole fight", "Dodged before the boss", "Enemies shot down", "With bombs", "Enemies on screen", "Bullets on screen", "Ships that flew into a harmless bullet"], [...runs.flatMap(r => MARKS.filter(([m]) => r.sets[m]).map(([m]) => row(r.name, m, r.sets[m]))), row("Zoey, 16 recordings", "–", D.zoey), row("random play", "–", D.random)]));
}
