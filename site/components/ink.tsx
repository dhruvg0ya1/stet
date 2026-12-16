/** Pen strokes. Each is a path drawn once by hand, so a page of ticks does not look stamped. */
const TICKS = ["M6 19 C9 22 11 25 13 28 C17 19 23 10 32 4", "M5 17 C8 20 11 24 12 29 C16 18 24 9 33 6", "M7 20 C9 21 11 24 13 27 C18 17 22 12 30 5"];
const CROSSES = ["M7 7 C14 14 21 22 29 30 M30 6 C22 14 14 22 6 29", "M8 5 C15 13 22 21 28 31 M29 8 C21 15 13 22 7 30", "M6 8 C13 15 22 22 30 29 M28 5 C21 14 14 23 8 31"];
const QUERIES = ["M11 12 C11 5 25 4 25 12 C25 18 17 17 17 24 M17 30.5 L17.2 31", "M10 11 C12 4 26 5 25 13 C24 18 18 18 18 23 M18 30 L18.3 30.6"];
const FILL = "M7 13 C13 8 22 7 28 11 C20 12 12 14 6 19 C14 15 24 14 30 17 C22 18 12 20 7 24 C14 21 24 20 29 23 C22 24 15 26 11 29 C16 28 21 28 25 28";

const pick = (list: string[], seed: string) => list[[...seed].reduce((a, c) => a + c.charCodeAt(0), 0) % list.length];

export function Stroke({ kind, seed = "a", delay = 0, draw = false, label }: { kind: "pass" | "fail" | "query" | "blank"; seed?: string; delay?: number; draw?: boolean; label?: string }) {
  if (kind === "blank") return <svg viewBox="0 0 36 36" aria-label={label} role={label ? "img" : undefined} aria-hidden={!label}><path className="stroke" d="M11 18 L25 18" opacity=".45" pathLength={1} /></svg>;
  const d = pick(kind === "pass" ? TICKS : kind === "fail" ? CROSSES : QUERIES, seed);
  return (
    <svg viewBox="0 0 36 36" className={draw ? "draw" : undefined} style={{ ["--d" as string]: `${delay}ms` }} aria-label={label} role={label ? "img" : undefined} aria-hidden={!label}>
      <path className="stroke" d={d} pathLength={1} />
    </svg>
  );
}

export const Darken = () => (
  <svg viewBox="0 0 36 36" aria-hidden="true">
    <path className="stroke" d={FILL} pathLength={1} />
  </svg>
);

/** A loose loop round the keyed option, or a line through something. Stretches to the box it sits in. */
export function Loop({ draw = false, delay = 0, tight = false }: { draw?: boolean; delay?: number; tight?: boolean }) {
  return (
    <svg viewBox="0 0 100 40" preserveAspectRatio="none" className={`pointer-events-none absolute text-red ${tight ? "-inset-2 size-[calc(100%+16px)]" : "-inset-x-3 -inset-y-1.5 h-[calc(100%+12px)] w-[calc(100%+24px)]"} ${draw ? "draw" : ""}`} style={{ ["--d" as string]: `${delay}ms` }} aria-hidden="true">
      <path className="stroke" pathLength={1} d="M58 3 C30 0 4 6 3 20 C2 35 34 39 58 37 C84 35 98 28 97 18 C96 6 70 2 44 5" />
    </svg>
  );
}
export function Through({ draw = false, delay = 0, className = "text-red" }: { draw?: boolean; delay?: number; className?: string }) {
  return (
    <svg viewBox="0 0 100 20" preserveAspectRatio="none" className={`pointer-events-none absolute inset-x-[-4px] top-0 h-full w-[calc(100%+8px)] ${className} ${draw ? "draw" : ""}`} style={{ ["--d" as string]: `${delay}ms` }} aria-hidden="true">
      <path className="stroke" pathLength={1} d="M1 12 C22 9 47 13 99 8" />
    </svg>
  );
}

export function Bubble({ children, on, small }: { children?: React.ReactNode; on?: boolean; small?: boolean }) {
  return (
    <span className={`bubble${on ? " on" : ""}${small ? " small" : ""}`} aria-hidden="true">
      {children}
      <Darken />
    </span>
  );
}
