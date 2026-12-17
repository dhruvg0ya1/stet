"use client";
import { useMemo, useState } from "react";
import { rich } from "@/lib/rich";
import { Bubble, Loop } from "./ink";

type Row = { kind: "doubt" | "problem"; asked: string; wanted: string; was: number; now: number; before: string[]; after: string[] };
export type Lookups = { titles: Record<string, string>; also: Record<string, string[]>; rows: Row[] };

const FOUND = 5;
const PILES = [
  ["fixed", "Put right by the other names", (r: Row) => r.was > FOUND && r.now <= FOUND],
  ["missed", "Still missed", (r: Row) => r.now > FOUND && r.was > FOUND],
  ["worse", "Made worse", (r: Row) => r.now > FOUND && r.was <= FOUND],
  ["fine", "Found both times", (r: Row) => r.now <= FOUND && r.was <= FOUND],
] as const;
const nth = (n: number) => `${n}${n % 100 > 10 && n % 100 < 14 ? "th" : (["th", "st", "nd", "rd"][n % 10] ?? "th")}`;
const H = ({ html }: { html: string }) => <span dangerouslySetInnerHTML={{ __html: html }} />;

/** Every search in the test set can be looked at, the misses as easily as the hits. */
export function Searches({ titles, also, rows }: Lookups) {
  const piles = useMemo(() => PILES.map(([k, name, has]) => ({ k, name, rows: rows.filter(has) })).filter((p) => p.rows.length), [rows]);
  const [pile, setPile] = useState<string>(piles[0].k);
  const [at, setAt] = useState(0);
  const these = piles.find((p) => p.k === pile)!.rows;
  const r = these[at % these.length];
  const list = (ids: string[], rank: number, name: string, named = false) => (
    <div className="min-w-0">
      <h4 className="label">{name}</h4>
      <ol className="mt-2 grid gap-1.5">
        {ids.map((id, i) => {
          const hit = id === r.wanted;
          return (
            <li key={id} className={`grid grid-cols-[1.4rem_1fr] gap-x-3 ${hit ? "font-bold" : ""}`}>
              <span className={`num relative h-6 w-4 self-start justify-self-center text-center ${hit ? "" : "text-soft"}`}>{i + 1}{hit && <Loop draw tight />}</span>
              <span><H html={rich(titles[id])} />{hit && named && <span className="block text-[0.95rem] font-normal leading-snug text-soft">Also: {also[id].join("; ")}.</span>}</span>
            </li>
          );
        })}
      </ol>
      {rank > FOUND && <p className="hand red write mt-3 text-[1.1rem]">The right card came {nth(rank)}.</p>}
    </div>
  );
  return (
    <div className="sheet">
      <div role="radiogroup" aria-label="Which searches to look at" className="flex flex-wrap gap-x-7 gap-y-1 border-b-[1.5px] border-rule px-5 py-4 sm:px-8">
        {piles.map((p) => <button key={p.k} type="button" role="radio" aria-checked={p.k === pile} className="pick" onClick={() => { setPile(p.k); setAt(0); }}><Bubble small />{p.name} ({p.rows.length})</button>)}
      </div>
      <div className="grid gap-x-14 gap-y-7 px-5 py-7 sm:px-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.5fr)]" aria-live="polite">
        <div>
          <p className="label">{r.kind === "doubt" ? "A student's doubt" : "An exam question"}</p>
          <p className="blue mt-1.5 text-[1.22rem] leading-snug"><H html={rich(r.asked)} /></p>
          <p className="mt-4">It needs the card <b><H html={rich(titles[r.wanted])} /></b>.</p>
        </div>
        <div key={pile + at} className="grid gap-x-10 gap-y-7 sm:grid-cols-2">
          {list(r.before, r.was, "Cards as first written")}
          {list(r.after, r.now, "With their other names", true)}
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-x-5 gap-y-3 border-t-[1.5px] border-rule px-5 py-4 sm:px-8">
        <button type="button" className="btn line" onClick={() => setAt((at + 1) % these.length)}>Show another</button>
        <p className="num text-soft">{(at % these.length) + 1} of {these.length}</p>
      </div>
    </div>
  );
}
