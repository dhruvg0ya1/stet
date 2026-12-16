"use client";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import type { Mark, Verdict } from "@/lib/types";
import { Strip } from "./Boxes";
import { Bubble } from "./ink";

export type Row = { n: number; id: string; section: string; topic: string; text: string; lod: number; format: string; verdict: Verdict; marks: Mark[] };
const WORD: Record<Verdict, string> = { stands: "Stands", waits: "Waits for a person", struck: "Struck" };

function Group({ name, value, options, set }: { name: string; value: string; options: [string, string][]; set: (v: string) => void }) {
  return (
    <div role="radiogroup" aria-label={name} className="flex flex-wrap items-center gap-x-5">
      {options.map(([v, label]) => (
        <button key={v} type="button" role="radio" aria-checked={value === v} className="pick" onClick={() => set(v)}><Bubble small />{label}</button>
      ))}
    </div>
  );
}

export function BankList({ rows }: { rows: Row[] }) {
  const [f, setF] = useState({ section: "all", lod: "all", verdict: "all", q: "" });
  useEffect(() => {
    const p = new URLSearchParams(location.search);
    setF((s) => ({ section: p.get("section") ?? s.section, lod: p.get("level") ?? s.lod, verdict: p.get("verdict") ?? s.verdict, q: p.get("q") ?? s.q }));
  }, []);
  const change = (k: keyof typeof f, v: string) => {
    const next = { ...f, [k]: v };
    setF(next);
    const p = new URLSearchParams();
    if (next.section !== "all") p.set("section", next.section);
    if (next.lod !== "all") p.set("level", next.lod);
    if (next.verdict !== "all") p.set("verdict", next.verdict);
    if (next.q) p.set("q", next.q);
    history.replaceState(null, "", p.size ? `?${p}` : location.pathname);
  };
  const shown = useMemo(() => rows.filter((r) => (f.section === "all" || r.section === f.section) && (f.lod === "all" || String(r.lod) === f.lod) && (f.verdict === "all" || r.verdict === f.verdict) && (!f.q || `${r.text} ${r.topic}`.toLowerCase().includes(f.q.toLowerCase()))), [rows, f]);
  const ids = new Set(shown.map((r) => r.id));
  return (
    <div className="grid items-start gap-8 xl:grid-cols-[minmax(0,1fr)_316px]">
      <div className="min-w-0">
        <div className="mb-5 grid gap-x-10 gap-y-1 md:flex md:flex-wrap">
          <Group name="Section" value={f.section} set={(v) => change("section", v)} options={[["all", "All sections"], ["VARC", "VARC"], ["DILR", "DILR"], ["QA", "Quant"]]} />
          <Group name="Level" value={f.lod} set={(v) => change("lod", v)} options={[["all", "Any level"], ["1", "Level 1"], ["2", "Level 2"], ["3", "Level 3"]]} />
          <Group name="Verdict" value={f.verdict} set={(v) => change("verdict", v)} options={[["all", "Any verdict"], ["stands", "Stands"], ["waits", "Waits"], ["struck", "Struck"]]} />
          <label className="flex items-center gap-3 font-medium">Find <input type="text" value={f.q} onChange={(e) => change("q", e.target.value)} placeholder="mixture, train, seat…" className="w-56" /></label>
        </div>
        <p className="mb-3 font-semibold" aria-live="polite">{shown.length === rows.length ? `${rows.length} questions` : `${shown.length} of ${rows.length} questions`}</p>
        <ul className="sheet">
          {shown.map((r) => (
            <li key={r.id} className="border-b-[1.5px] border-form-deep last:border-b-0">
              <Link href={`/bank/${r.id}`} className="group grid grid-cols-[2.6rem_minmax(0,1fr)] gap-x-3 px-4 py-4 no-underline hover:bg-[#fff8fa] hover:no-underline sm:px-6 md:grid-cols-[2.8rem_minmax(0,1fr)_auto]">
                <span className="label num pt-0.5 text-[1.1rem]">{r.n}</span>
                <span className="min-w-0">
                  <span className="blue line-clamp-2 text-[1.12rem] leading-snug">{r.text}</span>
                  <span className="mt-1 block text-[0.98rem] text-soft">{r.topic}, level {r.lod}{r.format === "tita" ? ", typed answer" : ""}</span>
                </span>
                <span className="col-start-2 mt-2 flex items-center gap-4 md:col-start-3 md:mt-0 md:grid md:content-center md:justify-items-end md:gap-1">
                  <Strip marks={r.marks} />
                  <span className={`tag ${r.verdict}`}>{WORD[r.verdict]}</span>
                </span>
              </Link>
            </li>
          ))}
          {!shown.length && <li className="px-6 py-10 text-center">Nothing in the bank fits that. Try a shorter word, or clear the filters.</li>}
        </ul>
      </div>
      <aside className="sheet sticky top-6 hidden px-5 pb-5 pt-4 xl:block" aria-label="Question palette">
        <h2 className="mb-3 text-[1.35rem] tracking-tight">Question palette</h2>
        <div className="grid grid-cols-8 gap-x-1.5 gap-y-1.5">
          {rows.map((r) => (
            <Link key={r.id} href={`/bank/${r.id}`} title={`Question ${r.n}: ${WORD[r.verdict]}`} className={`num grid size-[30px] place-items-center rounded-full border-[1.6px] text-[0.8rem] font-semibold no-underline hover:no-underline ${r.verdict === "stands" ? "border-print bg-print text-white" : r.verdict === "waits" ? "border-print bg-white text-print" : "border-red bg-white text-red line-through"} ${ids.has(r.id) ? "" : "opacity-20"}`}>{r.n}</Link>
          ))}
        </div>
        <p className="mt-4 text-[0.96rem] leading-snug text-soft">Dark: stands. Empty: waits for a person. Crossed: struck.</p>
      </aside>
    </div>
  );
}
