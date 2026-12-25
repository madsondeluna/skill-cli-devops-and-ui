/**
 * Pictures made of typed characters: lists, checklists, agent cards, meters.
 *
 * Optional companion to theme.ts, next to loaders.ts. Every function here is
 * a picture: it takes the state and returns rows of [text, role] pieces. It
 * is pure: no terminal access, no keyboard, no I/O, no dependency. The caller
 * owns the loop and the keys.
 *
 *   import { stepsRows, GRADIENT, STRONG } from "./cards";
 *   import { sampleGradient, theme } from "./theme";
 *
 *   const t = theme();
 *   for (const row of stepsRows(items, tick)) {
 *     // role is a theme role, STRONG (bold fg) or GRADIENT (sampled by column)
 *   }
 *
 * Roles a piece can carry: FG, STRONG, MUTED, BORDER, ACCENT, ACCENT2, OK,
 * WARN, ERR and GRADIENT.
 *
 * The pictures are adapted from cli-kit by Ben Gordon
 * (https://github.com/benjilx/cli-kit), MIT License, Copyright (c) 2026 Ben
 * Gordon. The full notice is in LICENSE-cli-kit.txt and travels with this
 * file. Changes from the original: named colours replaced by roles, the
 * glyphs of the skill for done, failed and pointer, the selected row marked
 * by weight, an ASCII fallback, and the functions that read keys or run
 * commands left out. The Python template ships the same module, and the two
 * produce identical rows.
 */

export const FG = "fg", STRONG = "strong", MUTED = "muted", BORDER = "border";
export const ACCENT = "accent", ACCENT2 = "accent2", OK = "ok", WARN = "warn", ERR = "err", GRADIENT = "gradient";
export type CardRole = "fg" | "strong" | "muted" | "border" | "accent" | "accent2" | "ok" | "warn" | "err" | "gradient";
export type Piece = [text: string, role: CardRole];
export type Row = Piece[];
export type Rows = Row[];

const SPIN = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏", SPIN_ASCII = "-\\|/";
const POINTER = "❯", DONE = "✓", FAILED = "✗", TODO = "·", DOT = "●", CURSOR = "█", CUT = "…";
const ANSI = /\x1b\[[0-9;]*m/g;
const BIT = [[1, 2, 4, 64], [8, 16, 32, 128]];
const ASCII: Record<string, string> = {
  "❯": ">", "✓": "+", "✗": "x", "·": ".", "●": "*", "…": "~", "╭": "+", "╮": "+", "╰": "+", "╯": "+", "─": "-", "│": "|",
  "┏": "#", "┓": "#", "┗": "#", "┛": "#", "━": "=", "┃": "#", "█": "#", "░": "-", "▁": "_", "▔": "-", "▄": ".",
  "▏": "|", "▎": "|", "▍": "|", "▌": "|", "▋": "#", "▊": "#", "▉": "#",
};

function asciiCell(ch: string): string {
  const o = ch.charCodeAt(0);
  if (o < 128) return ch;
  if (o >= 0x2800 && o <= 0x28ff) {
    let dots = 0;
    for (let b = o - 0x2800; b; b >>= 1) dots += b & 1;
    return !dots ? " " : dots < 3 ? "." : dots < 6 ? ":" : "#";
  }
  return ASCII[ch] ?? "?";
}

/** Drop empty pieces, and transliterate one cell for one cell when asked. */
function finish(rows: Rows, unicode: boolean): Rows {
  return rows.map((row) => row.filter(([text]) => text).map(([text, role]): Piece =>
    [unicode ? text : Array.from(text, asciiCell).join(""), role]));
}

/** The rows as plain strings, trailing spaces removed. */
export function plain(rows: Rows): string[] {
  return rows.map((row) => row.map(([text]) => text).join("").replace(/\s+$/, ""));
}

const rep = (s: string, n: number): string => s.repeat(Math.max(0, n));
const clamp = (x: number): number => Math.max(0, Math.min(1, x));
const round = (x: number): number => Math.floor(x + 0.5);
const ease = (x: number): number => { const c = clamp(x); return c * c * (3 - 2 * c); };
const chars = (s: string): string[] => Array.from(s);
const len = (s: string): number => chars(s).length;
const cut = (s: unknown, n: number): string => {
  const c = chars(String(s).replace(ANSI, "").replace(/\t/g, "  "));
  return c.length > n ? c.slice(0, Math.max(0, n - 1)).join("") + CUT : c.join("");
};
const spin = (tick: number, unicode: boolean): string => {
  const frames = unicode ? SPIN : SPIN_ASCII;
  return frames[((tick % frames.length) + frames.length) % frames.length];
};
/** Green up to half, amber past it, red past four fifths. */
const level = (share: number): CardRole => (share > 0.8 ? ERR : share > 0.5 ? WARN : OK);

const boxTop = (title: string, inner: number): Row =>
  [["╭─ ", BORDER], [title, STRONG], [" " + rep("─", inner - 3 - len(title)) + "╮", BORDER]];
const boxLine = (parts: Row, inner: number): Row => {
  const used = parts.reduce((n, [text]) => n + len(text), 0);
  return [["│ ", BORDER], ...parts, [rep(" ", inner - 1 - used) + "│", BORDER]];
};
const boxBottom = (inner: number): Row => [["╰" + rep("─", inner) + "╯", BORDER]];

// --- pick: one from a list ---

export function pickMatch(items: unknown[], query: string): string[] {
  const q = String(query || "").toLowerCase();
  return items.map(String).filter((s) => s.toLowerCase().includes(q));
}

/** A list with the chosen row marked. `at` is the row among the matches, `query` is what was typed to filter. */
export function pickRows(items: unknown[] = [], at = 0, query = "", title = "", height = 7, width = 43, unicode = true): Rows {
  const wide = Math.max(20, Math.trunc(width)), tall = Math.max(1, Math.trunc(height)), found = pickMatch(items, query);
  const n = found.length;
  const sel = n ? Math.max(0, Math.min(n - 1, Math.trunc(at))) : 0;
  const rows: Rows = [];
  if (title) rows.push([["? ", ACCENT], [cut(title, wide - 2), STRONG]]);
  rows.push(query ? [["/ ", MUTED], [cut(query, wide - 2), FG]] : [["/ type to filter", MUTED]]);
  const top = Math.max(0, Math.min(sel - Math.floor(tall / 2), n - tall));
  for (let i = top; i < top + tall; i++) {
    if (i >= n) rows.push([]);
    else if (i === sel) rows.push([[POINTER + " ", ACCENT], [cut(found[i], wide - 2), STRONG]]);
    else rows.push([["  " + cut(found[i], wide - 2), MUTED]]);
  }
  rows.push([[n ? `${sel + 1} of ${n}` : "nothing matches", MUTED]]);
  return finish(rows, unicode);
}

// --- steps: commands as a checklist ---

export interface Step { name: string; state?: "todo" | "run" | "done" | "fail"; seconds?: number }
const took = (seconds: number): string => (Math.floor(Math.max(0, seconds) * 10 + 1e-6) / 10).toFixed(1) + "s";

/** A checklist. The last row is the count or where it stopped. */
export function stepsRows(items: Step[] = [], tick = 0, width = 43, unicode = true): Rows {
  const room = Math.max(24, Math.trunc(width)) - 9;
  const longest = Math.min(room, Math.max(0, ...items.map((s) => len(String(s.name)))));
  const rows: Rows = [];
  let total = 0, done = 0, failed = false;
  for (const s of items) {
    const name = cut(s.name, room), state = s.state ?? "todo", secs = s.seconds || 0;
    const pad = rep(" ", longest - len(name)), time = state === "todo" ? "" : took(secs);
    const tail: Piece = [rep(" ", 7 - time.length) + time, MUTED];
    if (state === "done") { done++; total += secs; rows.push([[DONE + " ", OK], [name + pad, FG], tail]); }
    else if (state === "fail") { failed = true; total += secs; rows.push([[FAILED + " ", ERR], [name + pad, FG], tail]); }
    else if (state === "run") rows.push([[spin(tick, unicode) + " ", GRADIENT], [name + pad, STRONG], tail]);
    else rows.push([[TODO + " " + name, MUTED]]);
  }
  const n = items.length, word = n === 1 ? " step" : " steps";
  if (failed) rows.push([[`Stopped at step ${done + 1} of ${n}`, ERR]]);
  else if (done === n && n) rows.push([[`${n}${word} in ${took(total)}`, MUTED]]);
  else rows.push([[`${done} of ${n}${word}`, MUTED]]);
  return finish(rows, unicode);
}

// --- allow: a permission card ---

export const ALLOW_CHOICES: [string, string][] = [["once", "Allow once"], ["always", "Always allow"], ["no", "No"]];

/** Who wants to do what, the thing itself, and the choices. `at` is the chosen row. */
export function allowRows(who = "agent", what = "run a command", detail = "", at = 0, width = 41, choices = ALLOW_CHOICES, unicode = true): Rows {
  const inner = Math.max(30, Math.trunc(width)) - 2;
  const sel = Math.max(0, Math.min(choices.length - 1, Math.trunc(at)));
  const rows: Rows = [boxTop("Permission", inner), boxLine([[cut(who + " wants to " + what, inner - 2), FG]], inner),
    boxLine([], inner), boxLine([["  " + cut(detail, inner - 4), ACCENT2]], inner), boxLine([], inner)];
  choices.forEach(([, label], i) => {
    rows.push(boxLine(i === sel ? [[POINTER + " ", ACCENT], [label, STRONG]] : [["  " + label, MUTED]], inner));
  });
  rows.push(boxBottom(inner));
  return finish(rows, unicode);
}

// --- ask: a question card ---

function wrap(s: string, n: number): string[] {
  const out: string[] = [];
  let line = "";
  for (const w of String(s).split(" ").filter(Boolean)) {
    const word = chars(w).slice(0, n).join("");
    if (line && len(line) + 1 + len(word) > n) { out.push(line); line = word; }
    else line = line ? line + " " + word : word;
  }
  if (line || !out.length) out.push(line);
  return out;
}

/** The question, its choices, and a last row to type in. `text` is what was typed on the last one. */
export function askRows(question = "", options: unknown[] = [], at = 0, text = "", width = 41, unicode = true): Rows {
  const inner = Math.max(30, Math.trunc(width)) - 2, opts = options.map(String), n = opts.length;
  const sel = Math.max(0, Math.min(n, Math.trunc(at)));
  const rows: Rows = [boxTop("Question", inner)];
  for (const line of wrap(question, inner - 2)) rows.push(boxLine([[line, FG]], inner));
  rows.push(boxLine([], inner));
  opts.forEach((o, i) => {
    rows.push(boxLine(i === sel ? [[POINTER + " ", ACCENT], [cut(o, inner - 4), STRONG]] : [["  " + cut(o, inner - 4), MUTED]], inner));
  });
  const typed = chars(String(text)).slice(-(inner - 5)).join("");
  const last: Row = sel !== n ? [["  Something else", MUTED]]
    : typed ? [[POINTER + " ", ACCENT], [typed, STRONG], [CURSOR, ACCENT]]
    : [[POINTER + " ", ACCENT], [CURSOR, ACCENT], ["Type your answer", MUTED]];
  rows.push(boxLine(last, inner));
  rows.push(boxBottom(inner));
  return finish(rows, unicode);
}

// --- meter: usage in big digits ---

const FONT: Record<string, string[]> = {
  "0": ["###", "# #", "# #", "# #", "###"], "1": [" # ", "## ", " # ", " # ", "###"], "2": ["###", "  #", "###", "#  ", "###"],
  "3": ["###", "  #", "###", "  #", "###"], "4": ["# #", "# #", "###", "  #", "  #"], "5": ["###", "#  ", "###", "  #", "###"],
  "6": ["###", "#  ", "###", "# #", "###"], "7": ["###", "  #", "  #", "  #", "  #"], "8": ["###", "# #", "###", "# #", "###"],
  "9": ["###", "# #", "###", "  #", "###"], "%": ["##  #", "## # ", "  #  ", " # ##", "#  ##"],
};

const money = (cost: number): string => {
  const cents = Math.floor(Math.max(0, cost) * 100 + 0.5);
  return `${Math.floor(cents / 100)}.${String(cents % 100).padStart(2, "0")}`;
};
const tokenCount = (v: number): string => {
  const n = Math.max(0, Math.floor(v));
  if (n < 1000) return `${n} tokens`;
  return n < 1e6 ? (Math.floor(n / 100) / 10).toFixed(1) + "k tokens" : (Math.floor(n / 100000) / 10).toFixed(1) + "M tokens";
};
const share = (p: number): string => {
  const v = Math.floor(Math.max(0, p) * 10 + 0.5) / 10;
  return "+" + (v % 1 === 0 ? String(v) : v.toFixed(1)) + "%";
};
const until = (v: number): string => {
  const s = Math.max(0, Math.floor(v));
  if (s >= 3600) return `resets in ${Math.floor(s / 3600)} h ${Math.floor((s % 3600) / 60)} m`;
  return "resets in " + (s >= 60 ? `${Math.floor(s / 60)} m` : `${s} s`);
};
function big(text: string, dollars: boolean): string[] {
  const rows = ["", "", "", "", ""];
  for (let i = 0; i < text.length; i++) {
    const ch = text[i], dot = ch === ".";
    const gap = i === 0 ? "" : dot || text[i - 1] === "." ? " " : "  ";
    for (let r = 0; r < 5; r++) rows[r] += gap + (dot ? (r === 4 ? "▄" : " ") : FONT[ch][r].replace(/#/g, "█"));
  }
  return dollars ? rows.map((s, r) => (r === 2 ? "$ " : "  ") + s) : rows;
}

export interface MeterStep { name?: string; percent?: number; cost?: number; done?: boolean }
export interface MeterState {
  /** Share of a plan used, 0 to 100, where 100 is the whole plan. Leave out for dollars. */
  percent?: number;
  /** Seconds until the plan resets, or text to show in its place. */
  resets?: number | string;
  cost?: number; tokens?: number; seconds?: number; steps?: MeterStep[]; title?: string; tick?: number;
}

/**
 * Usage in big digits. With `percent`: ok up to 50, warn past 50, err past 80.
 * Without it, `cost` in dollars and `tokens`. A step that is not done gets a
 * spinner. The numbers are the caller's: this only draws them.
 */
export function meterRows(state: MeterState = {}, unicode = true): Rows {
  const { percent, resets, cost = 0, tokens = 0, seconds = 0, steps = [], title = "USAGE METER", tick = 0 } = state;
  const plan = percent !== undefined && percent !== null;
  const used = plan ? Math.floor(Math.max(0, percent as number) + 1e-9) : 0;
  const tone: CardRole = plan ? level(used / 100) : ACCENT;
  const digits = plan ? big(String(used) + "%", false) : big(money(cost), true);
  const name = cut(title, 30);
  const inner = Math.max(25, digits[0].length + 4, len(name) + 6);
  const info = plan ? (resets === undefined || resets === null ? "" : typeof resets === "number" ? until(resets) : cut(resets, inner - 8)) : tokenCount(tokens);
  const left = Math.floor((inner - digits[0].length) / 2), secs = `${Math.floor(Math.max(0, seconds) + 1e-6)} s`;
  const edge: Piece = ["│", BORDER];
  const rows: Rows = [boxTop(name, inner), [["│" + rep(" ", inner) + "│", BORDER]]];
  for (const d of digits) rows.push([edge, [rep(" ", left) + d + rep(" ", inner - left - d.length), tone], edge]);
  rows.push([["│" + rep(" ", inner) + "│", BORDER]]);
  rows.push([edge, [" " + info + rep(" ", Math.max(1, inner - 2 - len(info) - secs.length)) + secs + " ", MUTED], edge]);
  rows.push(boxBottom(inner));
  for (const s of steps) {
    const price = plan ? share(s.percent || 0) : "$" + money(s.cost || 0);
    const label = cut(s.name || "", inner - 3 - price.length);
    const mark: Piece = s.done ? [DOT, OK] : [spin(tick, unicode), GRADIENT];
    rows.push([mark, [" " + label + rep(" ", inner - 1 - len(label) - price.length), FG], [" " + price, MUTED]]);
  }
  return finish(rows, unicode);
}

// --- compact: a session pressed into one line ---

const COMPACT_BAR = 22;

/** One line of a session: a mark in front of a tool call, plain for the user's line, muted for the rest. */
function sessionRow(s: string, dim: boolean): Row {
  if (s.startsWith(DOT)) return [[DOT, dim ? MUTED : OK], [s.slice(1), dim ? MUTED : FG]];
  return [[s, dim || !s.startsWith(">") ? MUTED : STRONG]];
}

/**
 * lines.length + 3 rows: the context bar, then the session being pressed.
 * `progress` runs from 0 to 1. `start` and `end` are how full the context is,
 * 0 to 1, where 1 is the whole window. The summary is the caller's.
 */
export function compactRows(lines: unknown[] = [], summary = "", progress = 0, start = 0.92, end = 0.08, width = 43, unicode = true): Rows {
  const wide = Math.max(40, Math.trunc(width));
  const rowsIn = lines.map((l) => cut(l, wide));
  const n = rowsIn.length, q = clamp(progress), e = ease(q);
  const full = clamp(start + (end - start) * e);
  const eighths = round(full * COMPACT_BAR * 8);
  const bar = rep("█", eighths >> 3) + (eighths & 7 ? "▏▎▍▌▋▊▉"[(eighths & 7) - 1] : "");
  const pct = String(Math.floor(full * 100 + 1e-9)) + "%";
  const label = q <= 0 ? "Context" : q < 1 ? "Compacting" : "Compacted";
  const rows: Rows = [[[label + rep(" ", 12 - label.length), MUTED], [bar, level(full)],
    [rep("░", COMPACT_BAR - bar.length), BORDER], [rep(" ", 6 - pct.length) + pct, FG]]];
  if (q >= 1 || n === 0) {
    rows.push([], sessionRow(cut(summary.startsWith(DOT) ? summary : DOT + " " + summary, wide), false));
  } else {
    const k = Math.max(1, round(n + (1 - n) * e)), press = q > 0;
    rows.push(press ? [[rep("▁", wide), BORDER]] : []);
    for (let j = 0; j < k; j++) rows.push(sessionRow(rowsIn[Math.min(n - 1, Math.floor(((j + 0.5) * n) / k))], e > 0.55));
    rows.push(press ? [[rep("▔", wide), BORDER]] : []);
  }
  while (rows.length < n + 3) rows.push([]);
  return finish(rows, unicode);
}

// --- waves: a download drawn as water ---

// Seven bubbles: how fast each one rises, where in its trip it starts, how far across it sits, and how big it is.
const WAVE_SPEED = [16, 21, 14, 23, 18, 20, 15];
const WAVE_START = [0.1, 0.55, 0.8, 0.3, 0.65, 0.2, 0.9];
const WAVE_PLACE = [0.12, 0.31, 0.47, 0.58, 0.72, 0.86, 0.95];
const WAVE_SIZE = [1.6, 2.1, 1.4, 2.2, 1.8, 1.5, 2];

/**
 * `height` rows of `width` cells: the level is the progress, a stream pours
 * in while it loads, and the surface settles as `after` runs 0 to 1. The
 * water takes the gradient, the surface ACCENT2, and the percent rides one
 * row above the water.
 */
export function wavesRows(progress: number, tick = 0, after = 0, width = 43, height = 8, unicode = true): Rows {
  const w = Math.max(10, Math.trunc(width)), hgt = Math.max(3, Math.trunc(height));
  const p = clamp(progress), t = tick / 30, dw = w * 2, dy = hgt * 4;
  const xs = round(dw * 0.14);
  const calm = p < 1 ? 1 : 1 - ease(after);
  const lvl = dy - p * (dy - 7);
  const top = new Array<number>(w * hgt).fill(0), body = new Array<number>(w * hgt).fill(0);
  const put = (b: number[], fx: number, fy: number): void => {
    const x = round(fx), y = round(fy);
    if (x >= 0 && x < dw && y >= 0 && y < dy) b[(y >> 2) * w + (x >> 1)] |= BIT[x & 1][y & 3];
  };
  const surf = (x: number): number => {
    const d = Math.abs(x - xs);
    return lvl + calm * (1.5 * Math.sin(x * 0.16 + t * 2.6) + Math.sin(x * 0.07 - t * 1.7) + 2.4 * Math.exp(-d / 9) * Math.sin(t * 10 - d * 0.7));
  };
  const bubbles: [number, number, number][] = [];
  for (let k = 0; k < 7; k++) {
    const y = dy + 4 - ((t * WAVE_SPEED[k] + WAVE_START[k] * dy) % (dy + 8));
    const x = 5 + WAVE_PLACE[k] * (dw - 10) + 1.5 * Math.sin(t * 3 + k);
    if (y > surf(x) + 5) bubbles.push([x, y, WAVE_SIZE[k]]);
  }
  const hollow = new Set<string>(); // the dots inside a bubble stay empty
  for (const [bx, by, br] of bubbles) {
    for (let x = Math.trunc(bx - br) - 2; x < Math.trunc(bx + br) + 3; x++) {
      for (let y = Math.trunc(by - br) - 2; y < Math.trunc(by + br) + 3; y++) {
        if ((x - bx) * (x - bx) + (y - by) * (y - by) <= br * br + 1) hollow.add(x + "," + y);
      }
    }
  }
  for (let x = 0; x < dw; x++) {
    const ys = round(surf(x));
    put(top, x, ys);
    put(top, x, ys + 1);
    const bit = BIT[x & 1], from = Math.max(0, ys + 3);
    for (let y = from + ((x + from) % 2); y < dy; y += 2) {
      if (!hollow.has(x + "," + y)) body[(y >> 2) * w + (x >> 1)] |= bit[y & 3];
    }
  }
  for (const [x, y, r] of bubbles) {
    const n = Math.ceil(r * 8);
    for (let i = 0; i < n; i++) { const a = (i / n) * 2 * Math.PI; put(top, x + r * Math.cos(a), y + r * Math.sin(a)); }
  }
  if (p < 1) { // the stream that pours in while it loads
    for (let y = 0; y < surf(xs); y++) { put(top, xs + ((y + tick) % 7 === 0 ? 1 : 0), y); put(top, xs + 1, y); }
  }
  const label = String(Math.floor(p * 100 + 1e-9)) + "%";
  const lr = Math.max(0, Math.floor((lvl - 3) / 4) - 1);
  const lc = Math.max(0, Math.min(w - label.length, round(w * 0.65) - 1));
  const rows: Rows = [];
  for (let r = 0; r < hgt; r++) {
    const out: Row = [];
    for (let c = 0; c < w; c++) {
      let ch: string, role: CardRole;
      if (r === lr && c >= lc && c < lc + label.length) { ch = label[c - lc]; role = STRONG; }
      else {
        const at = r * w + c, dots = top[at] | body[at];
        ch = dots ? String.fromCharCode(0x2800 + dots) : " ";
        role = top[at] ? ACCENT2 : dots ? GRADIENT : FG;
      }
      if (out.length && out[out.length - 1][1] === role) out[out.length - 1][0] += ch;
      else out.push([ch, role]);
    }
    rows.push(out);
  }
  return finish(rows, unicode);
}

// --- border: the edge of a box is the progress bar ---

const LIGHT: Record<string, string> = { h: "─", v: "│", tl: "╭", tr: "╮", br: "╯", bl: "╰" };
const HEAVY: Record<string, string> = { h: "━", v: "┃", tl: "┏", tr: "┓", br: "┛", bl: "┗" };

/** Where the i-th step of the bar sits: [row, column, which piece of the box]. */
function edgeAt(index: number, w: number, h: number): [number, number, string] {
  let i = index;
  if (i < w) return [0, i, i === 0 ? "tl" : i === w - 1 ? "tr" : "h"];
  i -= w;
  if (i < h - 2) return [i + 1, w - 1, "v"];
  i -= h - 2;
  if (i < w) return [h - 1, w - 1 - i, i === 0 ? "br" : i === w - 1 ? "bl" : "h"];
  i -= w;
  return [h - 2 - i, 0, "v"];
}

/**
 * `height` rows of `width` cells. The bar runs clockwise from the top left:
 * heavy and in the gradient where it is done, light in the border role where
 * it is not, and in the error role when `failed`. `lines` sit inside, one row
 * and two columns in.
 */
export function borderRows(progress: number, width = 40, height = 9, lines: unknown[] = [], failed = false, unicode = true): Rows {
  const w = Math.max(8, Math.trunc(width)), h = Math.max(3, Math.trunc(height));
  const total = 2 * (w + h) - 4, n = round(clamp(progress) * total);
  const grid: Piece[][] = Array.from({ length: h }, () => Array.from({ length: w }, (): Piece => [" ", FG]));
  for (let i = 0; i < total; i++) {
    const [r, c, k] = edgeAt(i, w, h);
    grid[r][c] = i < n ? [HEAVY[k], failed ? ERR : GRADIENT] : [LIGHT[k], BORDER];
  }
  const room = w - 6;
  const rows: Rows = [];
  for (let r = 0; r < h; r++) {
    if (r === 0 || r === h - 1) { rows.push(grid[r].map(([t, role]): Piece => [t, role])); continue; }
    const raw = r >= 2 && r < h - 1 && r - 2 < lines.length && lines[r - 2] !== null && lines[r - 2] !== undefined ? lines[r - 2] : "";
    let text = chars(String(raw).replace(ANSI, ""));
    if (text.length > room) text = [...text.slice(0, Math.max(0, room - 1)), ...(room > 0 ? [CUT] : [])];
    rows.push([grid[r][0], ["  " + text.join("") + rep(" ", w - 4 - text.length), FG], grid[r][w - 1]]);
  }
  const merged = rows.map((row) => {
    const out: Row = [];
    for (const [text, role] of row) {
      if (out.length && out[out.length - 1][1] === role) out[out.length - 1][0] += text;
      else out.push([text, role]);
    }
    return out;
  });
  return finish(merged, unicode);
}
