"use client";
import { useState } from "react";
import type { Twins as T } from "@/lib/types";

const STEPS: Record<string, number[]> = { a: [6, 8, 9, 10, 12, 15, 18, 20], b: [12, 15, 18, 20, 24, 30, 36], t: [2, 3, 4, 5] };
const NAME: Record<string, string> = { a: "First alone", b: "Second alone", t: "Second leaves after" };

export function Twins({ twins }: { twins: T }) {
  const [v, setV] = useState<Record<string, number>>({ a: 12, b: 24, t: 4 });
  const got = twins.points[`${v.a},${v.b},${v.t}`];
  const fill = (s: string) => s.split(/(⟦\w+⟧)/).map((p, i) => (i % 2 ? <b key={i} className="hand font-bold text-print">{v[p.slice(1, -1)]}</b> : <span key={i}>{p}</span>));
  const answer = got ? Number(got) ? String(Math.round(Number(got) * 100) / 100) : got : null;
  const side = (text: string, unit: string, from: string) => (
    <div className="sheet flex flex-col px-6 pb-5 pt-6 sm:px-8">
      <p className="label mb-2">{from}</p>
      <p className="blue grow text-[1.16rem] leading-[1.5]">{fill(text)}</p>
      <p className="hand red mt-4 border-t-[1.5px] border-rule pt-3 text-[1.7rem] font-bold leading-none">{answer ? `${answer} ${unit}` : "cannot happen"}</p>
    </div>
  );
  return (
    <div className="grid gap-5 lg:grid-cols-[1fr_250px_1fr]">
      {side(twins.a.stem, "days", "From the bank")}
      <div className="grid content-center gap-3 px-1">
        {Object.entries(STEPS).map(([k, list]) => (
          <label key={k} className="block font-semibold leading-tight">
            <span className="flex justify-between"><span>{NAME[k]}</span><span className="num">{v[k]}</span></span>
            <input type="range" min={0} max={list.length - 1} value={list.indexOf(v[k])} onChange={(e) => setV({ ...v, [k]: list[Number(e.target.value)] })} />
          </label>
        ))}
        <p className="text-[0.98rem] leading-snug text-soft">Move a slider. Both sheets get the same numbers.</p>
      </div>
      {side(twins.b.stem, "hours", "The copy we planted")}
    </div>
  );
}
