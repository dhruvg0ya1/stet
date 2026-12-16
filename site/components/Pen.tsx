"use client";

export type Ink = "black" | "blue" | "red" | "green";
const COLOUR: Record<Ink, string> = { black: "#17171c", blue: "#1b34b4", red: "#cf1530", green: "#07764a" };
const ORDER: Ink[] = ["black", "blue", "red", "green"];

/**
 * A four-colour pen. Each colour belongs to one author, so pressing a colour shows that author's work.
 * The drawing is for the mouse; the buttons under it do the same job for everyone.
 */
export function Pen({ on, names, press, single = false, label }: { on: Ink[]; names: Partial<Record<Ink, string>>; press: (i: Ink) => void; single?: boolean; label: string }) {
  const inks = ORDER.filter((i) => names[i]);
  const tip = on.length ? COLOUR[on[on.length - 1]] : "#9a9aa4";
  return (
    <div className="grid w-full max-w-[560px] gap-1" role={single ? "radiogroup" : "group"} aria-label={label}>
      <svg viewBox="0 0 560 70" className="hidden w-full sm:block" aria-hidden="true">
        <g stroke="#17171c" strokeWidth="1.7" strokeLinejoin="round">
          <path d="M4 35 L34 28 L34 42 Z" fill="#d5d7de" />
          <circle cx="5" cy="35" r="3.4" fill={tip} stroke="none" style={{ transition: "fill 200ms" }} />
          <path d="M34 27 L70 19 L70 51 L34 43 Z" fill="#f2f3f6" />
          <rect x="70" y="17" width="112" height="36" fill="#fff" />
          {Array.from({ length: 9 }, (_, i) => <path key={i} d={`M${82 + i * 11} 19 V51`} stroke="#c9ccd6" strokeWidth="2.4" />)}
          <rect x="182" y="15" width="222" height="40" fill="#fff" />
          <rect x="182" y="15" width="9" height="40" fill="#d9738f" stroke="none" />
          <path d="M182 15 V55" />
          <rect x="404" y="13" width="126" height="44" rx="3" fill="#fff" />
          <path d="M530 20 C548 20 552 28 552 35 C552 42 548 50 530 50" fill="#f2f3f6" />
          <path d="M262 11 H410 V4 H268 C262 4 258 11 262 11 Z" fill="#d5d7de" />
        </g>
        {ORDER.map((i, k) => {
          const active = on.includes(i);
          const y = 17.5 + k * 9.4;
          return (
            <g key={i} onClick={() => names[i] && press(i)} style={{ cursor: names[i] ? "pointer" : "default" }}>
              <rect x="418" y={y} width="100" height="7.4" rx="1" fill="#e6e7ec" />
              <rect x="462" y={y - 1.2} width="50" height="9.6" rx="2" fill={COLOUR[i]} style={{ transform: `translateX(${active ? -40 : 0}px)`, transition: "transform 190ms cubic-bezier(.23,1,.32,1)", opacity: names[i] ? 1 : 0.28 }} />
            </g>
          );
        })}
      </svg>
      <div className="flex flex-wrap gap-x-1 gap-y-1">
        {inks.map((i) => {
          const active = on.includes(i);
          return (
            <button key={i} type="button" role={single ? "radio" : undefined} aria-checked={single ? active : undefined} aria-pressed={single ? undefined : active} onClick={() => press(i)} className="flex min-h-11 items-center gap-2 rounded-[3px] px-3 font-semibold" style={{ background: active ? COLOUR[i] : "transparent", color: active ? "#fff" : COLOUR[i], transition: "background-color 160ms, color 160ms" }}>
              <span aria-hidden="true" className="block size-3 rounded-full border-2" style={{ borderColor: "currentColor", background: active ? "currentColor" : "transparent" }} />
              {names[i]}
            </button>
          );
        })}
      </div>
    </div>
  );
}
