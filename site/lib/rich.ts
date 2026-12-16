import katex from "katex";

const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const quotes = (s: string) =>
  s
    .replace(/(^|[\s(\[])"/g, "$1“")
    .replace(/"/g, "”")
    .replace(/(\w)'(\w)/g, "$1’$2")
    .replace(/(^|[\s(\[])'/g, "$1‘")
    .replace(/'/g, "’");

export const tex = (s: string, block = false) =>
  katex.renderToString(s.replace(/₹/g, "\\text{₹}"), { throwOnError: false, displayMode: block, output: "htmlAndMathml", strict: false });

/** Printed text to HTML. $...$ becomes maths, ⟦...⟧ is a number the proof knows about. */
export function rich(text: string): string {
  const inner = (s: string) =>
    s
      .split(/(\$[^$]+\$)/)
      .map((p, i) => (i % 2 ? tex(p.slice(1, -1)) : quotes(esc(p))))
      .join("");
  return text
    .split(/(⟦[^⟧]*⟧)/)
    .map((p, i) => (i % 2 ? `<span class="stet">${inner(p.slice(1, -1))}</span>` : inner(p)))
    .join("")
    .replace(/\n/g, "<br>");
}

/** The same text with the markup dropped, for lists and titles. */
export const plain = (text: string) =>
  text
    .replace(/[⟦⟧$]/g, "")
    .replace(/\\frac\{([^{}]*)\}\{([^{}]*)\}/g, "$1/$2")
    .replace(/\\times/g, "×")
    .replace(/\\le(q)?\b/g, "≤")
    .replace(/\\ge(q)?\b/g, "≥")
    .replace(/\\ldots|\\dots|\\cdots/g, "…")
    .replace(/\\(text|mathrm|left|right|log|sqrt)\b/g, (m) => ({ "\\log": "log", "\\sqrt": "√" })[m] ?? "")
    .replace(/[\\{}]/g, "");
