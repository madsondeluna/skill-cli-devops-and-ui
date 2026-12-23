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
 * file. Changes from the original: three renames (hearts to diamonds with
 * geometric glyphs, pacman to chomp, pong to rally), snake case state names,
 * the `done` spinner dropped because the template owns the completion glyph,
 * a fixed cell count per frame, and an ASCII transliteration. The Python
 * template ships the same module, and the two produce identical frames.
 */

/** Brightness of a piece: BRIGHT takes the gradient, DIM the border role, ALERT the error role. */
export const BRIGHT = 1, DIM = 0, ALERT = "alert";
export type Level = 1 | 0 | "alert";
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

export const SOBER = ["smooth", "fade", "water", "bricks", "zip", "lights", "classic", "diamonds", "barcode", "battery", "disco", "volume"] as const;
export const PLAYFUL = ["snake", "train", "domino", "mow", "fuse", "almost", "chomp", "rally", "decode", "fish", "bowling", "popcorn"] as const;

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

const ASCII: Record<string, string> = { "█": "#", "▓": "#", "▒": "=", "░": "-", "▏": "|", "▎": "|", "▍": "|", "▌": "|", "▐": "|", "▕": "|", "▋": "#", "▊": "#", "▉": "#", "▁": "_", "▂": "_", "▃": ".", "▄": "-", "▅": "=", "▆": "=", "▇": "#", "▔": "'", "▀": "\"", "▪": "=", "▬": "=", "╍": "-", "·": ".", "•": ".", "●": "O", "○": "o", "◉": "O", "◎": "o", "◌": ".", "◐": "(", "◓": "^", "◑": ")", "◒": "v", "◷": "/", "◶": "-", "◵": "\\", "◴": "|", "─": "-", "│": "|", "╪": "+", "◆": "*", "◇": ".", "◀": "<", "›": ">", "✔": "+", "✘": "x", "º": "o" };

/** Transliterate one frame, one cell for one cell, for a non UTF-8 terminal. */
export function toAscii(text: string): string {
  return Array.from(text, (ch) => (ch.charCodeAt(0) < 128 ? ch : ASCII[ch] ?? "?")).join("");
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
