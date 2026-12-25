/**
 * Loading states and state spinners made only of typed characters.
 *
 * Optional companion to theme.ts: copy it next to that file when a tool wants
 * a bar with a shape of its own, or a spinner whose frames say what the tool
 * is doing. It is pure: no terminal access, no I/O, no dependency. It returns
 * text and a brightness level per piece; the caller decides the colours.
 *
 *   import { ALERT, BRIGHT, STATES, barCells, stateFrames } from "./loaders";
 *   import { env, sampleGradient, theme } from "./theme";
 *
 *   // one frame of a bar: bright cells on the cycling gradient, by position
 *   const width = 26, now = Date.now() / 1000, t = theme();
 *   const spans: { ch: string; color: string }[] = [];
 *   for (const [text, level] of barCells("water", done / total, width, Math.floor(now * 30), 0, env.unicode)) {
 *     for (const ch of text) {
 *       const x = spans.length / width;
 *       spans.push({ ch, color: level === BRIGHT ? sampleGradient(x * 0.6 + now * 0.25) : level === ALERT ? t.err : t.border });
 *     }
 *   }
 *
 *   // a state spinner: its own frames and its own interval
 *   const frames = stateFrames("searching", env.unicode);
 *   const frame = frames[Math.floor(Date.now() / STATES.searching.interval) % frames.length];
 *
 * The shapes and the frames are adapted from cli-kit by Ben Gordon
 * (https://github.com/benjilx/cli-kit), MIT License, Copyright (c) 2026 Ben
 * Gordon. The full notice is in LICENSE-cli-kit.txt and travels with this
 * file. Changes from the original: four renames (hearts to diamonds with
 * geometric glyphs, pacman to chomp, pong to rally, the stars ramp to sparks
 * with four pointed marks), snake case state names, the `done` spinner
 * dropped because the template owns the completion glyph, a fixed cell count
 * per frame, named colours replaced by status levels, and an ASCII
 * transliteration. The Python template ships the same module, and the two
 * produce identical frames.
 *
 * Also here: RAMPS (12 strings in the form tqdm takes), ZOO (10 animals),
 * TOYS with toyRows (10 loading states two lines tall) and EFFECTS with
 * effectCells and effectSeconds (12 ways to print one line).
 */

/**
 * Level of a piece: BRIGHT takes the gradient, DIM the border role, and the
 * four named ones the status roles (ALERT is `err`). A shape never names a
 * colour, so it follows the palette. INVERSE is for text effects only.
 */
export const BRIGHT = 1, DIM = 0, ALERT = "alert", OK = "ok", WARN = "warn", INFO = "info", INVERSE = "inverse";
export type Level = 1 | 0 | "alert" | "ok" | "warn" | "info";
export type Cell = [text: string, level: Level];
/** (progress 0 to 1, width in cells, tick at 30 per second, 0 to 1 after completion) */
export type Shape = (p: number, w: number, f: number, h: number) => Cell[];

export const MIN_WIDTH = 10;
export const DEFAULT_WIDTH = 26;

const FULL = "█", LEFT = " ▏▎▍▌▋▊▉", UP = "▁▂▃▄▅▆▇█", NOISE = "#%&$?!/<>*+=";
const MID = "·", BULLET = "•", HLINE = "─", ON = "●", OFF = "○";

const rep = (s: string, n: number): string => s.repeat(Math.max(0, n));
const round = (x: number): number => Math.floor(x + 0.5);
// The same input always gives the same number in 0 to 1, so nothing flickers.
const hash = (a: number, b = 0): number => { const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); };

export const BARS: Record<string, Shape> = {
  // --- sober: a filled region that grows, nothing to read ---
  smooth(p, w) {
    const n = round(p * w * 8), full = n >> 3, part = n & 7;
    return [[rep(FULL, full) + (part ? LEFT[part] : ""), 1], [rep(MID, w - full - (part ? 1 : 0)), 0]];
  },
  fade(p, w) {
    const x = p * (w + 3);
    let s = "";
    for (let i = 0; i < w; i++) {
      const d = x - i;
      if (d >= 4 || p >= 1) s += "█"; else if (d >= 3) s += "▓"; else if (d >= 2) s += "▒"; else if (d >= 1) s += "░"; else break;
    }
    return [[s, 1], [rep(MID, w - s.length), 0]];
  },
  water(p, w, f) {
    const a = 1.7 * Math.min(1, p * 5) * Math.min(1, (1 - p) * 4);
    let s = "";
    for (let i = 0; i < w; i++) {
      const v = p * 7 + 1 + a * Math.sin(i * 0.62 - f * Math.PI * 2 / 40) + a * 0.5 * Math.sin(i * 0.29 + f * Math.PI * 2 / 60);
      s += UP[Math.max(0, Math.min(7, round(v) - 1))];
    }
    return [[s, 1]];
  },
  bricks(p, w) {
    const n = Math.floor(w / 2), q = p * n, k = Math.min(n, Math.floor(q)), r = q - k, start = 2 * n - 2;
    const at = round(start + (2 * k - start) * Math.min(1, r * 1.25) ** 2);
    return [[(rep("█▌", k) + (k < n ? rep(" ", at - 2 * k) + "█▌" : "")).slice(0, w).padEnd(w), 1]];
  },
  zip(p, w) {
    const x = Math.floor(p * w);
    return [[rep("╪", x) + (x < w ? "◆" : ""), 1], [rep(":", w - x - 1), 0]];
  },
  lights(p, w, f, h) {
    const n = Math.floor(w / 2), on = Math.floor(p * n + 1e-9), out: Cell[] = [];
    for (let i = 0; i < n; i++) {
      out.push([HLINE, 0]);
      out.push(i < on ? [h > 0 && (i + (f >> 2)) % 3 === 0 ? OFF : ON, 1] : [OFF, 0]);
    }
    out.push([rep(" ", w % 2), 0]);
    return out;
  },
  classic(p, w) {
    const x = round(p * (w - 2));
    return [["[" + rep("#", x), 1], [rep("-", w - 2 - x), 0], ["]", 1]];
  },
  diamonds(p, w) {
    const all = Math.floor(w / 2), n = Math.floor(p * all + 1e-6);
    return [[rep("◆ ", n), 1], [rep("◇ ", all - n) + rep(" ", w % 2), 0]];
  },
  barcode(p, w, f, h) {
    const x = Math.floor(p * w), at = h > 0.1 && h < 0.75 ? Math.floor((h - 0.1) / 0.65 * w) : -1;
    const code = "▌▏█▌▎▌▏██▌▏▎█▌▌▏█▎▌██▏▌▎█▌";
    return Array.from({ length: w }, (_, i): Cell => i === at ? ["│", "alert"] : i < x ? [code[i % 26], 1] : [MID, 0]);
  },
  battery(p, w, f) {
    const cells = Math.floor((w - 2) / 3), n = Math.floor(p * cells + 1e-6), out: Cell[] = [["[", 1]];
    for (let i = 0; i < cells; i++) {
      const on = i < n || (i === n && (f >> 3) % 2 === 1);
      out.push(on ? ["██", 1] : ["░░", 0]);
      if (i < cells - 1) out.push([" ", 0]);
    }
    out.push(["]▪", 1], [rep(" ", w - cells * 3 - 2), 0]);
    return out;
  },
  disco(p, w, f) {
    const x = round(p * w);
    let s = "";
    for (let i = 0; i < x; i++) {
      const v = (Math.sin(f * Math.PI * 2 / 20 + i * 1.9) + Math.sin(f * Math.PI * 2 / 30 + i * 0.8) + 2) / 4;
      s += UP[Math.min(7, Math.floor(v * 8))];
    }
    return [[s, 1], [rep("▁", w - x), 0]];
  },
  volume(p, w) {
    const x = round(p * w);
    let s = "";
    for (let i = 0; i < w; i++) s += UP[Math.min(7, Math.floor(i / w * 8))];
    return [[s.slice(0, x), 1], [s.slice(x), 0]];
  },

  // --- playful: a character, a scene or a sentence ---
  snake(p, w, f) {
    const x = Math.min(w - 1, Math.floor(p * w));
    let body = "", food = "";
    for (let i = 0; i < x; i++) body += (i + Math.floor(f / 9)) % 2 ? "~" : "-";
    for (let i = x + 1; i < w; i++) food += i % 3 === 2 ? BULLET : " ";
    return [[body + "@", 1], [food, 0]];
  },
  train(p, w, f) {
    const x = round(p * w);
    const t = rep(Math.floor(f / 9) % 2 ? "[oo]-" : "[••]-", Math.floor(w / 5) + 2) + "[##>";
    return [[t.slice(t.length - x), 1], [rep(HLINE, w - x), 0]];
  },
  domino(p, w) {
    const x = Math.floor(p * (w + 2)), down = Math.max(0, x - 2), lean = Math.min(w, x) - down;
    return [[rep("▁", down) + rep("/", lean), 1], [rep("|", w - down - lean), 0]];
  },
  mow(p, w, f) {
    const x = Math.floor(p * w), body = "\\o=o".slice(Math.max(0, 4 - x)), n = x - body.length;
    const clip = n > 0 ? (p < 1 && (f >> 2) % 2 ? "'" : ".") : "";
    return [[rep(".", Math.max(0, n - 1)) + clip + (p >= 1 ? "...." : body), 1], [rep('"', w - x), 0]];
  },
  fuse(p, w, f, h) {
    if (p >= 1) {
      const m = h < 0.18 ? "*" : h < 0.34 ? "* *" : h < 0.5 ? "*  ·  *" : "*  · boom ·  *";
      const a = Math.floor((w - m.length) / 2);
      return [[rep(" ", a) + m + rep(" ", w - a - m.length), 1]];
    }
    const x = Math.floor(p * (w - 1));
    return [[rep(" ", x), 1], ["*+x+"[(f >> 1) % 4], 1], [rep(HLINE, w - x - 2), 0], [ON, 1]];
  },
  almost(p, w) {
    const x = round(p * w), s = "i said i was almost there.".padEnd(w).slice(0, x);
    return x < w ? [[s + FULL, 1], [rep(MID, w - x - 1), 0]] : [[s, 1]];
  },
  chomp(p, w, f) {
    if (p >= 1) return [[rep("-", w - 1), 0], ["C", 1]];
    const x = Math.min(w - 1, Math.floor(p * w));
    let rest = "";
    for (let i = x + 1; i < w; i++) rest += i % 3 === 1 ? BULLET : " ";
    return [[rep("-", x), 0], [(f >> 2) % 2 ? "C" : "c", 1], [rest, 1]];
  },
  rally(p, w, f) {
    const x = Math.floor(p * (w - 1)), room = w - 1 - x;
    if (room < 1) return [[rep(FULL, w - 1) + "|", 1]];
    const span = Math.max(1, room - 1), q = (f * 0.55) % (2 * span);
    const b = Math.min(room - 1, round(q < span ? q : 2 * span - q));
    return [[rep(FULL, x) + rep(" ", b) + "o" + rep(" ", room - 1 - b) + "|", 1]];
  },
  decode(p, w, f) {
    const x = Math.floor(p * w);
    let noise = "";
    for (let i = x; i < w; i++) noise += NOISE[Math.floor(hash(i, f >> 1) * 12)];
    return [["worth every second of it..".padEnd(w, ".").slice(0, x), 1], [noise, 0]];
  },
  fish(p, w, f) {
    const x = round(p * w), body = ((f >> 3) % 2 ? "><(((º>" : ">-(((º>").slice(Math.max(0, 7 - x));
    let sea = "";
    for (let i = 0; i < w; i++) sea += (i + (f >> 2)) % 6 < 3 ? "~" : "-";
    return [[sea.slice(0, Math.max(0, x - body.length)), 0], [body, 1], [sea.slice(x), 0]];
  },
  bowling(p, w, f, h) {
    const lane = w - 5;
    if (p >= 1) {
      if (h < 0.45) return [[rep("_", lane), 0], [h < 0.15 ? "\\/i\\/" : h < 0.3 ? "_\\_/_" : "_____", 1]];
      const a = Math.floor((w - 9) / 2);
      return [[rep("_", a), 0], [" strike! ", 1], [rep("_", w - 9 - a), 0]];
    }
    const x = Math.min(lane - 1, Math.floor(p * lane));
    return [[rep("_", x), 0], [ON, 1], [rep("_", lane - x - 1), 0], ["iiiii", 1]];
  },
  popcorn(p, w) {
    const n = Math.floor(p * w + 1e-6);
    const order = Array.from({ length: w }, (_, i) => i).sort((a, b) => hash(a, 4) - hash(b, 4));
    const rank = new Array<number>(w);
    order.forEach((i, r) => { rank[i] = r; });
    return Array.from({ length: w }, (_, i): Cell =>
      rank[i] >= n ? [".", 0] : [p < 1 && rank[i] === n - 1 ? "*" : hash(i, 9) > 0.5 ? "O" : "o", 1]);
  },
};

// --- ramps: plain strings, the rule tqdm uses for `ascii=` ---

/** First character empty, last one full, the ones between are the steps of the leading edge. */
export const RAMP_CHARS: Record<string, string> = {
  eighths: " ▏▎▍▌▋▊▉█", arrow: " >=", pies: "○◔◑◕●", shade: " ░▒▓█", tiles: "▱▰", bubbles: " .oO@",
  braille: " ⠁⠃⠇⡇⣇⣧⣷⣿", lines: "-=≡", sparks: "✧✦", rise: " ▁▂▃▄▅▆▇█", dots: "·•●", sticks: "_/|",
};

for (const [name, chars] of Object.entries(RAMP_CHARS)) {
  BARS[name] = (p, w) => {
    const ns = chars.length - 1, n = Math.trunc(p * w * ns), full = Math.floor(n / ns), part = n % ns;
    if (full >= w) return [[rep(chars[ns], w), 1]];
    return [[rep(chars[ns], full) + (part ? chars[part] : ""), 1], [rep(chars[0], w - full - (part ? 1 : 0)), 0]];
  };
}

// --- zoo: ten animals, one line each ---

/** Join single characters back into pieces. */
function join<T>(cells: [string, T][]): [string, T][] {
  const out: [string, T][] = [];
  for (const [ch, tone] of cells) {
    if (out.length && out[out.length - 1][1] === tone) out[out.length - 1][0] += ch;
    else out.push([ch, tone]);
  }
  return out;
}

Object.assign(BARS, {
  bunny(p, w, _f, h) {
    const x = Math.floor(p * (w - 5));
    const row = (a: number, b: number, on: 0 | 1): Cell => {
      let s = "";
      for (let i = a; i < b; i++) s += i % 3 === 1 && i !== x - 1 && i !== x + 5 ? (on ? "." : "v") : " ";
      return [s, on];
    };
    const body = p >= 1 ? (h > 0.4 ? "(^.^)" : "(\\_/)") : x % 3 ? "(|_|)" : "(\\_/)";
    return [row(0, x, 1), [body, 1], row(x + 5, w, 0)];
  },
  worm(p, w) {
    const k = Math.floor(p * 2 * Math.floor((w - 5) / 2) + 1e-9);
    const x = p >= 1 ? w - 5 : 2 * (k >> 1);
    if (k & 1) return [[rep("_", x + 2), 1], ["/\\o", OK], [rep(MID, w - x - 5), 0]];
    return [[rep("_", x), 1], ["----o", OK], [rep(MID, w - x - 5), 0]];
  },
  frog(p, w) {
    const n = Math.floor((w - 2) / 6), s = p * n;
    const k = Math.min(n, Math.floor(s + 1e-9));
    const q = k < n ? s - k : 0;
    const air = q > 0.6 ? 1 + Math.min(4, Math.floor(((q - 0.6) / 0.4) * 5)) : 0;
    const arc = "." + MID + "'" + MID + ".";
    const cells: Cell[] = [];
    for (let i = 0; i < w; i++) {
      const j = Math.floor((i - 1) / 6), d = i - 1 - 6 * j;
      if (i < 1 || j > n || (j === n && d)) cells.push([" ", 0]);
      else if (!d) cells.push(j === k && !air ? ["@", OK] : ["o", j <= k ? 1 : 0]);
      else if (j < k) cells.push([arc[d - 1], 1]);
      else if (j === k && air) cells.push(d === air ? ["@", OK] : d < air ? [arc[d - 1], 1] : [" ", 0]);
      else cells.push([" ", 0]);
    }
    return join(cells);
  },
  lizard(p, w, f, h) {
    const reach = w - 6;
    const n = p < 1 ? Math.floor(p * reach) : Math.floor(reach * (1 - h) + 1e-9);
    const body: Cell = ["@=(o>", p < 1 / 3 ? INFO : p < 2 / 3 ? WARN : OK];
    if (p >= 1 && h >= 1) return [body, [rep(" ", w - 5), 0]];
    if (p < 1) return [body, [rep(HLINE, n), ALERT], [rep(" ", reach - n), 0], [(f >> 2) % 2 ? "*" : "+", 1]];
    return [body, [rep(HLINE, n) + "*", ALERT], [rep(" ", reach - n), 0]];
  },
  spider(p, w, f) {
    const x = Math.floor(p * (w - 1));
    return [[rep(HLINE, x), 1], [p < 1 && (f >> 3) % 2 ? "Ж" : "ж", 1], [rep(MID, w - 1 - x), 0]];
  },
  ducks(p, w, f) {
    const s = p * 5, n = Math.min(5, Math.floor(s + 1e-9));
    const cells: Cell[] = Array.from({ length: w }, (_, i): Cell => [(i + (f >> 3)) % 4 < 2 ? "~" : "-", 0]);
    const put = (at: number, text: string, tone: Level): void => {
      for (let i = 0; i < text.length; i++) if (at + i >= 0 && at + i < w) cells[at + i] = [text[i], tone];
    };
    put(w - 5, "_(o)>", 1);
    for (let k = 0; k < 5; k++) {
      const slot = w - 5 - 4 * (k + 1);
      if (k < n) put(slot, "_o>", WARN);
      else if (k === n) put(Math.floor((s - n) * (slot + 3)) - 3, "_o>", WARN);
    }
    return join(cells);
  },
  snail(p, w, f, h) {
    const x = Math.floor(p * (w - 3));
    return [[rep("_", x), 1], [p >= 1 && h > 0.5 ? "_@ " : (f >> 4) % 4 ? "_@\"" : "_@'", 1], [rep("_", w - 3 - x), 0]];
  },
  bat(p, w, f, h) {
    const x = Math.floor(p * (w - 9));
    const sky = (a: number, b: number, tone: 0 | 1): Cell => {
      let s = "";
      for (let i = a; i < b; i++) s += hash(i, 3) > 0.62 ? (tone ? "*" : ".") : " ";
      return [s, tone];
    };
    const body = p >= 1 && h > 0.4 ? "\\/^-.-^\\/" : (f >> 2) % 2 ? "\\/^._.^\\/" : "/\\^._.^/\\";
    return [sky(0, x, 1), [body, 1], sky(x + 9, w, 0)];
  },
  mouse(p, w, _f, h) {
    const x = Math.floor(p * (w - 10));
    const bite = p < 1 ? 0 : Math.min(4, Math.floor(h * 5 + 1e-9));
    let crumbs = "";
    for (let i = x + 6; i < w - 4; i++) crumbs += i % 2 ? "." : " ";
    return [[rep(" ", x + bite), 0], ["~(_)°>", 1], [crumbs, 0], ["[o°]".slice(bite), WARN]];
  },
  crab(p, w, f, h) {
    const x = Math.floor(p * (w - 7));
    const body = p >= 1 ? ((f >> 2) % 2 && h < 1 ? "\\(;,;)/" : "V(;,;)V") : (f >> 3) % 2 ? "v(;,;)v" : "V(;,;)V";
    return [[rep(".", x), 1], [body, ALERT], [rep(".", w - 7 - x), 0]];
  },
} satisfies Record<string, Shape>);

export const SOBER = ["smooth", "fade", "water", "bricks", "zip", "lights", "classic", "diamonds", "barcode", "battery", "disco", "volume"] as const;
export const PLAYFUL = ["snake", "train", "domino", "mow", "fuse", "almost", "chomp", "rally", "decode", "fish", "bowling", "popcorn"] as const;
export const RAMPS = Object.keys(RAMP_CHARS);
export const ZOO = ["bunny", "worm", "frog", "lizard", "spider", "ducks", "snail", "bat", "mouse", "crab"] as const;

// ---------------------------------------------------------------------------
// State spinners
// ---------------------------------------------------------------------------

export interface State {
  /** What the tool says it is doing. */
  verb: string;
  /** Milliseconds per frame, specific to the state. */
  interval: number;
  /** Every frame has the same cell count. */
  frames: string[];
  /** Explicit fallback; absent means transliterate. */
  ascii?: string[];
}

export const STATES: Record<string, State> = {
  thinking: { verb: "Thinking", interval: 200, frames: ["◌", "○", "◎", "◉", "◉", "◎", "○", "◌"] },
  thinking_deeper: { verb: "Thinking deeper", interval: 400, frames: ["◐", "◓", "◑", "◒"] },
  planning: { verb: "Planning", interval: 100, frames: ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"], ascii: ["-", "\\", "|", "/"] },
  searching: { verb: "Searching", interval: 100, frames: ["●···", "·●··", "··●·", "···●", "···●", "··●·", "·●··", "●···"] },
  reading: { verb: "Reading", interval: 200, frames: ["▬╍╍╍", "╍▬╍╍", "╍╍▬╍", "╍╍╍▬", "╍╍╍╍"] },
  writing: { verb: "Writing", interval: 100, frames: ["█   ", "█   ", "▪█  ", "▪█  ", "▪▪█ ", "▪▪█ ", "▪▪▪█", "▪▪▪█", "▪▪▪ ", "▪▪▪ ", "▪▪▪ ", "▪▪▪ ", "▪▪▪█", "▪▪▪█", "▪▪▪█", "▪▪▪█"] },
  streaming: { verb: "Streaming", interval: 100, frames: ["▁▃▅▇", "▃▅▇█", "▅▇█▇", "▇█▇▅", "█▇▅▃", "▇▅▃▁", "▅▃▁▃", "▃▁▃▅"] },
  reviewing: { verb: "Reviewing", interval: 200, frames: ["····", "✔···", "✔✔··", "✔✔✘·", "✔✔✘✔", "✔✔✘✔", "✔✔✘✔", "✔✔✘✔", "✔✔✘✔", "····"] },
  finding_the_bug: { verb: "Finding the bug", interval: 100, frames: ["████", "████", "████", "██··", "██··", "██··", "·█··", "·█··", "·█··", "·▐··", "·▐··", "·▐··", "·▐··", "·▐··", "·▐··", "·▐··", "·▐··", "·▐··", "·▐··", "·▐··"] },
  running_tests: { verb: "Running tests", interval: 200, frames: ["○○○○", "○○○○", "○●○○", "○●○●", "●●○●", "●●●●", "●●●●", "●●●●"] },
  compiling: { verb: "Compiling", interval: 100, frames: ["▌  ▐", "▌  ▐", "▌  ▐", "▐  ▌", " ▌▐ ", " ▐▌ ", " ▐▌ ", " ▐▌ "] },
  installing: { verb: "Installing", interval: 100, frames: ["▁▁▁▁", "▔▁▁▁", "▀▁▁▁", "▄▁▁▁", "▄▔▁▁", "▄▀▁▁", "▄▄▁▁", "▄▄▔▁", "▄▄▀▁", "▄▄▄▁", "▄▄▄▔", "▄▄▄▀", "▄▄▄▄", "▄▄▄▄", "▄▄▄▄", "▄▄▄▄"] },
  deploying: { verb: "Deploying", interval: 100, frames: ["▁▁▁", "▁▁▁", "▂▁▁", "▃▁▁", "▄▁▁", "▅▂▁", "▆▃▁", "▇▄▁", "█▅▂", "▀▆▃", "▔▇▄", " █▅", "▁▀▆", "▁▔▇", "▁ █", "▁▁▀", "▁▁▔", "▁▁ ", "▁▁▁", "▁▁▁"] },
  spinning_up: { verb: "Spinning up", interval: 100, frames: ["|", "/", "-", "\\"] },
  connecting: { verb: "Connecting", interval: 100, frames: ["●──○", "○•─○", "○─•○", "○──●", "○──●", "○─•○", "○•─○", "●──○"] },
  retrying: { verb: "Retrying", interval: 100, frames: ["●··▕", "●··▕", "●··▕", "●··▕", "●··▕", "●··▕", "·●·▕", "··●▕", "··●▐", "··●▐", "··●▕", "··●▕", "··●▕", "··●▕", "··●▕", "··●▕"] },
  rate_limited: { verb: "Rate limited", interval: 500, frames: ["◷", "◶", "◵", "◴"] },
  waiting_for_you: { verb: "Waiting for you", interval: 500, frames: ["◉", "○"] },
  handing_off: { verb: "Handing off", interval: 100, frames: ["◉···", "◉···", "◉···", "◉›··", "◉·›·", "◉··›", "◉··●", "◉›·●", "◉·›●", "◉·●●", "◉›●●", "◉●●●", "◉●●●", "◉●●●", "◉●●●", "◉●●●", "◉●●●", "◉●●●", "◉●●●", "◉●●●"] },
  compacting: { verb: "Compacting", interval: 100, frames: ["░░░░", "░░░░", "░░░░", "░░░░", "░░░░", "▒░░ ", "▒░░ ", "▒▒  ", "▒▒  ", "▓░  ", "▓░  ", "█   ", "█   ", "█   ", "█   ", "█   ", "█   ", "█   ", "█   ", "█   "] },
  undoing: { verb: "Undoing", interval: 100, frames: ["···◀", "··◀◀", "·◀◀·", "◀◀··", "◀···"] },
  random_selection: { verb: "Random selection", interval: 100, frames: ["○○○●", "○○●○", "○●○○", "○○●○", "○○○●", "○○●○", "●○○○", "○●○○", "○○○●", "○○○●", "○●○○", "○●○○", "○○○●", "○○○●", "○○●○", "○○●○", "●○○○", "●○○○", "●○○○", "○●○○", "○●○○", "○●○○", "○○●○", "○○●○", "○○●○", "○○●○", "○○●○", "○○●○", "··●·", "··●·", "··●·", "··●·", "··●·", "··●·", "··●·", "··●·", "··●·", "··●·", "··●·", "··●·", "●○○○", "○○●○", "○○○●", "○○●○", "○●○○", "●○○○", "○○○●", "○●○○", "○○●○", "○○●○", "○●○○", "○●○○", "●○○○", "●○○○", "○●○○", "○●○○", "●○○○", "●○○○", "●○○○", "○○●○", "○○●○", "○○●○", "●○○○", "●○○○", "●○○○", "●○○○", "●○○○", "●○○○", "●···", "●···", "●···", "●···", "●···", "●···", "●···", "●···", "●···", "●···", "●···", "●···"] },
};

// ---------------------------------------------------------------------------
// ASCII fallback
// ---------------------------------------------------------------------------

const ASCII: Record<string, string> = { "█": "#", "▓": "#", "▒": "=", "░": "-", "▏": "|", "▎": "|", "▍": "|", "▌": "|", "▐": "|", "▕": "|", "▋": "#", "▊": "#", "▉": "#", "▁": "_", "▂": "_", "▃": ".", "▄": "-", "▅": "=", "▆": "=", "▇": "#", "▔": "'", "▀": "\"", "▪": "=", "▬": "=", "╍": "-", "·": ".", "•": ".", "●": "O", "○": "o", "◉": "O", "◎": "o", "◌": ".", "◐": "(", "◓": "^", "◑": ")", "◒": "v", "◷": "/", "◶": "-", "◵": "\\", "◴": "|", "─": "-", "│": "|", "╪": "+", "◆": "*", "◇": ".", "◀": "<", "›": ">", "✔": "+", "✘": "x", "º": "o", "◔": "o", "◕": "O", "▱": "-", "▰": "#", "≡": "#", "✧": ".", "✦": "*", "Ж": "X", "ж": "x", "°": "o" };

/** Transliterate one frame, one cell for one cell, for a non UTF-8 terminal. */
export function toAscii(text: string): string {
  return Array.from(text, asciiCell).join("");
}

function asciiCell(ch: string): string {
  const o = ch.charCodeAt(0);
  if (o < 128) return ch;
  if (o >= 0x2800 && o <= 0x28ff) { // braille: by how many of its eight dots are set
    let dots = 0;
    for (let b = o - 0x2800; b; b >>= 1) dots += b & 1;
    return !dots ? " " : dots < 3 ? "." : dots < 6 ? ":" : "#";
  }
  return ASCII[ch] ?? "?";
}

function lookup<T>(name: string, table: Record<string, T>, what: string): T {
  if (!Object.prototype.hasOwnProperty.call(table, name)) {
    throw new Error(`no ${what} named "${name}"; valid names: ${Object.keys(table).join(", ")}`);
  }
  return table[name];
}

/** Frames of a state spinner; the ASCII set when `unicode` is false. */
export function stateFrames(name: string, unicode = true): string[] {
  const state = lookup(name, STATES, "state spinner");
  if (unicode) return state.frames;
  return state.ascii ?? state.frames.map(toAscii);
}

// ---------------------------------------------------------------------------
// Rendering a bar
// ---------------------------------------------------------------------------

/** Force a frame to exactly `width` cells, so the columns after it never move. */
function fit(cells: Cell[], width: number): Cell[] {
  const out: Cell[] = [];
  let room = width;
  for (const [raw, level] of cells) {
    if (room <= 0) break;
    const text = raw.slice(0, room);
    if (text) { out.push([text, level]); room -= text.length; }
  }
  if (room > 0) out.push([" ".repeat(room), 0]);
  return out;
}

const clamp = (x: number): number => Math.max(0, Math.min(1, x));

/**
 * One frame of a bar as [text, level] pieces, exactly `width` cells wide.
 *
 * `progress` is 0 to 1. `tick` advances 30 times a second and drives the
 * motion inside a frame; pass a constant for a still. `after` runs 0 to 1 once
 * the work is done, for the shapes that have an ending (lights, fuse, barcode,
 * bowling). Width is raised to MIN_WIDTH; the two sentence bars (`almost`,
 * `decode`) read best at 26.
 */
export function barCells(name: string, progress: number, width = DEFAULT_WIDTH, tick = 0, after = 0, unicode = true): Cell[] {
  const shape = lookup(name, BARS, "bar style");
  const w = Math.max(MIN_WIDTH, Math.trunc(width));
  const cells = fit(shape(clamp(progress), w, Math.trunc(tick), clamp(after)), w);
  return unicode ? cells : cells.map(([text, level]): Cell => [toAscii(text), level]);
}

/** The same frame as a plain string, for a log line or a test. */
export function barText(name: string, progress: number, width = DEFAULT_WIDTH, tick = 0, after = 0, unicode = true): string {
  return barCells(name, progress, width, tick, after, unicode).map(([text]) => text).join("");
}

// ---------------------------------------------------------------------------
// Toys: ten loading states that are two lines tall
// ---------------------------------------------------------------------------

// Every toy sets dots on a strip 44 dots wide and 8 tall, which is 22 cells by
// 2 rows of braille. A dot has a level, and a cell shows one level: the status
// levels win over bright, and bright over dim.
export const TOY_WIDTH = 22;
const TONES: Level[] = [1, 0, ALERT, WARN, OK, INFO];
const T_BRIGHT = 0, T_DIM = 1, T_ALERT = 2, T_WARN = 3, T_OK = 4, T_INFO = 5;
const BIT = [[1, 2, 4, 64], [8, 16, 32, 128]];
const TAU = Math.PI * 2;
const FIVE = [6, 14, 22, 30, 38];
const DEER = [".....#.#.", "......#..", "......##.", "#.....#..", ".######..", ".######.."];
const LEGS = [[".#....#..", ".#....#.."], [".#....#..", "#......#."], [".#....#..", "..#..#..."]];
const SLEIGH = ["##...........", ".##..........", ".##.......##.", ".###.....##..", ".##########..", "..########...", "...#....#...#", ".###########."];
const TRAIN = ["...........................####....#.", "...........................####....#.", "...........................####....#.", "#######..#######..#######..####.#####", "#######..#######..#######..##########", "#####################################", "##...##..##...##..##...##...##.##.##."];
const CANE: [number, number][] = [...Array.from({ length: 19 }, (_, i): [number, number] => [23 + i, 246]), [42, 126], [43, 15], [21, 198], [20, 183], [19, 126], [18, 240]];
const ease = (x: number): number => { const c = clamp(x); return c * c * (3 - 2 * c); };

class Strip {
  b: number[][] = Array.from({ length: 6 }, () => new Array<number>(44).fill(0));
  set(tone: number, fx: number, fy: number): void {
    const x = round(fx), y = round(fy);
    if (x >= 0 && x < 44 && y >= 0 && y < 8) this.b[tone][(y >> 2) * 22 + (x >> 1)] |= BIT[x & 1][y & 3];
  }
  line(tone: number, x0: number, y0: number, x1: number, y1: number): void {
    const n = Math.max(1, Math.ceil(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0))));
    for (let i = 0; i <= n; i++) this.set(tone, x0 + ((x1 - x0) * i) / n, y0 + ((y1 - y0) * i) / n);
  }
  fill(tone: number, cx: number, cy: number, r: number): void {
    for (let y = Math.floor(cy - r); y <= Math.ceil(cy + r); y++) {
      for (let x = Math.floor(cx - r); x <= Math.ceil(cx + r); x++) {
        if ((x - cx) * (x - cx) + (y - cy) * (y - cy) <= r * r + 0.3) this.set(tone, x, y);
      }
    }
  }
  art(tone: number, x: number, rows: string[]): void {
    rows.forEach((s, y) => { for (let i = 0; i < s.length; i++) if (s[i] === "#") this.set(tone, x + i, y); });
  }
}

type Toy = (c: Strip, p: number, f: number, h: number) => void;

export const TOYS: Record<string, Toy> = {
  jinglebells(c, _p, f, h) {
    const th = 0.7 * (1 - ease(h)) * Math.sin(((f / 30) * TAU) / 1.2);
    c.line(T_DIM, 10, 0, 34, 0);
    [14, 18, 22, 26, 30].forEach((x, i) => {
      const a = (i === 0 && th < 0) || (i === 4 && th > 0) ? th : 0;
      const bx = x + 5.5 * Math.sin(a), by = 5.5 * Math.cos(a);
      c.line(T_DIM, x, 1, bx, by - 2);
      c.fill(T_BRIGHT, bx, by, 1.5);
    });
  },
  sleigh(c, p) {
    const x = round(31 * ease(p));
    for (let i = 0; i < x; i += 2) c.set(T_DIM, i, 7);
    c.art(T_BRIGHT, x, SLEIGH);
  },
  toytrain(c, p, f, h) {
    const x = round(-27 + 34 * p);
    for (let i = 0; i < 44; i += 2) if (i < x - 1 || i > x + 37) c.set(T_DIM, i, 7);
    c.art(T_BRIGHT, x, TRAIN);
    for (let k = 0; k < 3; k++) {
      const px = x + 24 - 7 * k - (Math.floor(f / 5) % 7);
      if (k >= 3 * h && px >= 0) {
        c.set(T_BRIGHT, px, 0);
        if (k < 2) c.set(T_BRIGHT, px + 1, 0);
      }
    }
  },
  trees(c, p) {
    FIVE.forEach((cx, k) => {
      const q = clamp(p * 5 - k);
      if (!q) { for (const dx of [-3, -1, 1, 3]) c.set(T_DIM, cx + dx, 7); return; }
      const n = Math.max(1, round(q * 7));
      [1, 3, 5, 3, 5, 7, 1].forEach((w, j) => {
        if (j >= 7 - n) for (let x = 0; x < w; x++) c.set(T_BRIGHT, cx - (w >> 1) + x, j + 1);
      });
      if (q >= 1) c.set(T_BRIGHT, cx, 0);
    });
  },
  candycane(c, p, f) {
    const n = round(p * CANE.length), turn = p < 1 ? Math.floor(f / 10) : 0;
    CANE.forEach(([at, dots], i) => { c.b[i >= n ? T_DIM : (i + turn) % 2 ? T_ALERT : T_BRIGHT][at] |= dots; });
  },
  snowfall(c, p, f, h) {
    const t = f / 30, w = round(p * 44);
    const top = (x: number): number => 8 - Math.min(round(3.6 + 1.3 * Math.sin(x * 0.45) + 0.5 * Math.sin(x * 1.3 + 1)), w - x);
    for (let x = 0; x < w; x++) for (let y = top(x); y < 8; y++) c.set(T_BRIGHT, x, y);
    for (let i = 0; i < 16; i++) {
      const x = ((i * 7 + 3) % 44) + round(Math.sin(t * 1.3 + i));
      const y = Math.floor((t * (3 + (i % 3)) + i * 2.7) % 10) - 1;
      if (y < 9 * h - 1 || x < 0 || x > 43 || (x < w && y >= top(x) - 1)) continue;
      c.set(T_BRIGHT, x, y);
    }
  },
  slinky(c, _p, f, h) {
    const r = 1 - ease(h);
    for (let i = 0; i <= 600; i++) {
      const s = i / 600;
      c.set(T_BRIGHT, 1.5 + s * 41 + 2.4 * r * Math.sin(TAU * (s * 2.5 - f / 30 / 1.2)) * Math.sin(Math.PI * s), 3.5 + 3.4 * Math.sin(TAU * 10 * s));
    }
  },
  reindeer(c, p) {
    for (let k = 0; k < 4; k++) {
      const back = Math.max(0, (k + 1) / 4 - p) * 136;
      const x = round(34 - 11 * k - back);
      if (x < -8) continue;
      c.art(T_BRIGHT, x, DEER.concat(LEGS[back > 0 ? 1 + (Math.floor(back / 3) & 1) : 0]));
      c.set(k === 0 && back <= 0 ? T_ALERT : T_BRIGHT, x + 8, 2);
    }
  },
  fidget(c, p) {
    const a0 = -Math.PI / 2 - 40.5 + (p < 1 ? 81 * (p - (p * p) / 2) : 40.5);
    FIVE.forEach((cx, i) => {
      for (let k = 0; k < 3; k++) {
        const a = (i % 2 ? -1 : 1) * a0 + (k * TAU) / 3;
        c.fill(T_BRIGHT, cx + 2.9 * Math.cos(a), 3.5 + 2.9 * Math.sin(a), 0.8);
      }
      c.set(T_BRIGHT, cx, 3);
      c.set(T_BRIGHT, cx, 4);
    });
  },
  presents(c, p) {
    FIVE.forEach((cx, k) => {
      const q = clamp(p * 5 - k);
      if (!q) { for (const dx of [-3, -1, 1, 3]) c.set(T_DIM, cx + dx, 7); return; }
      const off = -round(Math.max(0, 1 - q / 0.7) * 5);
      for (let x = -3; x < 4; x++) {
        c.set(T_BRIGHT, cx + x, 3 + off);
        if (x) for (let y = 4; y < 8; y++) c.set(T_BRIGHT, cx + x, y + off);
      }
      if (q >= 1) { c.set(T_BRIGHT, cx - 1, 1); c.set(T_BRIGHT, cx + 1, 1); c.set(T_BRIGHT, cx, 2); }
    });
  },
};

/**
 * One frame of a two-line loading state: two rows, each TOY_WIDTH cells. Same
 * arguments as barCells, with a fixed width of 22. The ASCII fallback keeps
 * the outline only.
 */
export function toyRows(name: string, progress: number, tick = 0, after = 0, unicode = true): Cell[][] {
  const draw = lookup(name, TOYS, "two-line loading state");
  const strip = new Strip();
  draw(strip, clamp(progress), Math.trunc(tick), clamp(after));
  const rows: Cell[][] = [];
  for (const row of [0, 1]) {
    const cells: Cell[] = [];
    for (let i = 0; i < TOY_WIDTH; i++) {
      const at = row * TOY_WIDTH + i;
      let dots = 0, tone: Level = 1;
      for (const layer of [T_ALERT, T_WARN, T_OK, T_INFO]) {
        if (!dots && strip.b[layer][at]) { dots = strip.b[layer][at]; tone = TONES[layer]; }
      }
      if (!dots) {
        dots = strip.b[T_BRIGHT][at] | strip.b[T_DIM][at];
        tone = strip.b[T_BRIGHT][at] || !dots ? 1 : 0;
      }
      const ch = dots ? String.fromCharCode(0x2800 + dots) : " ";
      cells.push([unicode ? ch : asciiCell(ch), tone]);
    }
    rows.push(join(cells));
  }
  return rows;
}

// ---------------------------------------------------------------------------
// Text effects: twelve ways to print one line
// ---------------------------------------------------------------------------

/**
 * BRIGHT for the plain text, a number between 0 and 1 for a grey that far
 * from the background, INVERSE for reverse video, ALERT and INFO for the two
 * colours of `glitch`.
 */
export type Tone = number | string;
export type ToneCell = [text: string, tone: Tone];
const DROPS = ["'", MID, ".", "_"];
const ABC = "abcdefghijklmnopqrstuvwxyz", DIGITS = "0123456789";
const mod = (a: number, n: number): number => ((a % n) + n) % n;

function flap(ch: string, left: number): string {
  const low = ch.toLowerCase();
  const a = low.length === 1 ? ABC.indexOf(low) : -1;
  if (a >= 0) { const c = ABC[mod(a - left, 26)]; return ch === low ? c : c.toUpperCase(); }
  const n = DIGITS.indexOf(ch);
  return n >= 0 ? DIGITS[mod(n - left, 10)] : ch;
}

const EFFECT_SECONDS: Record<string, (n: number) => number> = {
  typewriter: (n) => n * 0.125, flip: (n) => 0.5 + n * 0.08, decode: (n) => 0.3 + n * 0.1, slide: () => 0.9,
  unfold: () => 0.9, squeeze: () => 1.1, wave: () => 1.5, fade: (n) => 0.6 + n * 0.07, highlight: () => 1.25,
  shuffle: (n) => 0.25 + n * 0.08, glitch: () => 1.3, rain: () => 1.25,
};
export const EFFECTS = Object.keys(EFFECT_SECONDS);

/** How long the effect takes on this text, in seconds. */
export function effectSeconds(name: string, text: string): number {
  return lookup(name, EFFECT_SECONDS, "text effect")(Array.from(text).length);
}

/**
 * The line at `seconds` into the effect, as [text, tone] pieces. Once the
 * effect has finished the result is the plain text in one piece. `tick`
 * advances 30 times a second and drives the noise; it follows `seconds` when
 * left out, so the same moment always gives the same line.
 */
export function effectCells(name: string, text: string, seconds: number, tick?: number, unicode = true): ToneCell[] {
  const total = effectSeconds(name, text);
  const m = Array.from(text);
  if (seconds >= total || !m.length) return text ? [[text, 1]] : [];
  const s = Math.max(0, seconds), nAll = m.length;
  const f = tick === undefined ? Math.floor(s * 30 + 1e-6) : Math.trunc(tick);
  const out = new Map<number, ToneCell>();
  const put = (c: number, chars: string[], tone: Tone = 1): void => {
    chars.forEach((ch, i) => { if (c + i >= 0) out.set(c + i, [ch, tone]); });
  };
  if (name === "typewriter") {
    const n = Math.min(nAll, Math.floor((s / (nAll * 0.125)) * (nAll + 1)));
    put(0, m.slice(0, n));
    if (n < nAll || (f >> 4) % 2 === 0) put(n, [FULL]);
  } else if (name === "flip") {
    m.forEach((ch, i) => {
      if (ch === " ") return;
      const left = Math.ceil((0.5 + i * 0.08 - s) * 15);
      out.set(i, left <= 0 ? [ch, 1] : [flap(ch, left), 0.6]);
    });
  } else if (name === "decode") {
    m.forEach((ch, i) => {
      if (s > 0.25 + i * 0.1) out.set(i, [ch, 1]);
      else if (ch !== " ") out.set(i, [NOISE[Math.floor(hash(i, f >> 1) * 12)], 0.5]);
    });
  } else if (name === "slide") {
    const u = 1 - clamp(s / 0.9), x = round(14 * u * u * u);
    put(x, m);
    if (x) put(0, new Array<string>(x).fill(MID), 0.3);
  } else if (name === "unfold") {
    const half = nAll / 2;
    const n = Math.min(Math.ceil(half), Math.ceil(clamp(s / 0.9) * half));
    const mid = Math.floor(half), a = Math.max(0, mid - n), b = Math.min(nAll, mid + n);
    put(a, m.slice(a, b));
    if (a >= 1) put(a - 1, ["["], 0.55);
    if (b < nAll) put(b, ["]"], 0.55);
  } else if (name === "squeeze") {
    const g = 1 - ease(s / 1.1);
    m.forEach((ch, i) => put(i + round(i * g), [ch]));
  } else if (name === "wave") {
    const x = -2 + (s % 1.5) * (nAll + 1);
    m.forEach((ch, i) => out.set(i, Math.abs(i - x) < 1.6 ? [ch.toUpperCase(), 1] : [ch, 0.72]));
  } else if (name === "fade") {
    m.forEach((ch, i) => {
      const v = clamp((s - i * 0.07) / 0.6);
      if (v > 0.04) out.set(i, [ch, Math.ceil(v * 5) / 5]);
    });
  } else if (name === "highlight") {
    const n = Math.floor(clamp(s / 0.5) * nAll), a = Math.floor(clamp((s - 0.75) / 0.5) * nAll);
    put(0, m.slice(0, a));
    if (n > a) put(a, m.slice(a, n), INVERSE);
  } else if (name === "shuffle") {
    // The letters start in a mixed-up order that is the same every time, then go home one by one.
    const now = Array.from({ length: nAll }, (_, i) => i).sort((a, b) => hash(a, 7) - hash(b, 7));
    const n = Math.min(nAll, Math.max(0, Math.floor((s - 0.2) / 0.08)));
    for (let k = 0; k < n; k++) { const j = now.indexOf(k); now[j] = now[k]; now[k] = k; }
    now.forEach((src, i) => { if (m[src] !== " ") out.set(i, [m[src], i < n ? 1 : 0.6]); });
  } else if (name === "glitch") {
    m.forEach((ch, i) => {
      const v = hash(i, f >> 1);
      out.set(i, ch !== " " && v > 0.72 ? [NOISE[Math.floor(hash(i + 40, f >> 1) * 12)], v > 0.86 ? ALERT : INFO] : [ch, 1]);
    });
  } else if (name === "rain") {
    m.forEach((ch, i) => {
      if (ch === " ") return;
      const k = Math.floor((s - hash(i, 5) * 0.8) / 0.1);
      if (k >= 0) out.set(i, k < 4 ? [DROPS[k], 0.7] : [ch, 1]);
    });
  }
  if (!out.size) return [];
  const cells: ToneCell[] = [];
  for (let i = 0; i <= Math.max(...out.keys()); i++) cells.push(out.get(i) ?? [" ", 1]);
  while (cells.length && cells[cells.length - 1][0] === " ") cells.pop();
  return join(unicode ? cells : cells.map(([ch, tone]): ToneCell => [asciiCell(ch), tone]));
}
