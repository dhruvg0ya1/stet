"use client";
import { useState } from "react";
import type { LogicSet } from "@/lib/types";
import { Bubble, Through } from "./ink";

/** Take a clue away and see what the solver sees. Every combination was worked out in advance by the same solver. */
export function Clues({ set, setup, questions }: { set: LogicSet; setup?: string; questions: { n: number; href: string }[] }) {
  const all = (1 << set.clues.length) - 1;
  const [mask, setMask] = useState(all);
  const t = set.table[mask];
  const flip = (i: number) => setMask((m) => m ^ (1 << i));
  const count = t.n < 0 ? "More than 600" : t.n;
  return (
    <div className="sheet grid lg:grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)]">
      <div className="min-w-0 px-5 py-7 sm:px-9">
        {setup && <p className="blue mb-5 max-w-[36em] text-[1.14rem] leading-[1.5]" dangerouslySetInnerHTML={{ __html: setup }} />}
        <ol className="grid gap-1">
          {set.clues.map((c, i) => {
            const on = Boolean(mask & (1 << i));
            return (
              <li key={i}>
                <button type="button" aria-pressed={on} onClick={() => flip(i)} className="pick w-full items-start py-1.5">
                  <Bubble small on={on}>{i + 1}</Bubble>
                  <span className={`blue relative text-[1.12rem] leading-snug ${on ? "" : "opacity-60"}`}>{c.text}{!on && <Through draw className="text-print" />}</span>
                </button>
              </li>
            );
          })}
        </ol>
        {mask !== all && <button type="button" className="mt-4 min-h-11 font-semibold underline decoration-rule underline-offset-4" onClick={() => setMask(all)}>Put every clue back</button>}
      </div>
      <div className="min-w-0 border-t-[1.5px] border-rule px-5 py-7 sm:px-9 lg:border-l-[1.5px] lg:border-t-0" aria-live="polite">
        <p className="hand red text-[1.75rem] font-bold leading-tight">{count} {t.n === 1 ? "arrangement fits" : "arrangements fit"}</p>
        <p className="hand red mb-4 mt-1 text-[1.12rem]">
          {t.open.length === 0 ? "All the questions are still settled." : t.open.length === questions.length ? "None of the questions has a single answer any more." : `Q${t.open.join(", Q")} no longer ${t.open.length === 1 ? "has" : "have"} a single answer.`}
        </p>
        <div className="scroll-x" tabIndex={0} role="group" aria-label="Scrolls sideways on a narrow screen">
          <div className="grid w-max gap-2 pb-1">
            {t.show.map((row, i) => (
              <div key={`${mask}-${i}`} className="flex border-[1.5px] border-rule">
                {row.map((c, k) => (
                  <div key={k} className={`min-w-[68px] px-1.5 pb-1 pt-0.5 text-center ${k ? "border-l-[1.5px] border-rule" : ""} ${c.sub === "in" ? "bg-form" : ""}`}>
                    {c.top && <span className="label block truncate text-[0.74rem] leading-tight">{c.top}</span>}
                    <span className="block text-[1.3rem] font-bold leading-tight">{c.main}</span>
                    {c.sub && <span className="block text-[0.82rem] leading-tight text-soft">{c.sub}</span>}
                  </div>
                ))}
              </div>
            ))}
          </div>
        </div>
        {t.n > t.show.length && <p className="mt-2 text-soft">{t.show.length} of them shown.</p>}
        {t.n < 0 && <p className="text-soft">Too many to be worth drawing.</p>}
      </div>
    </div>
  );
}
