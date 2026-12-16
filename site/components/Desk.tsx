"use client";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import type { Mark, Verdict } from "@/lib/types";
import { Bubble, Loop, Stroke } from "./ink";
import { loadDesk, Sign, type Decision } from "./Sign";

export type Job = { id: string; n: number; topic: string; lod: number; asked: number; verdict: Verdict; why: string; stem: string; options: { label: string; html: string }[]; key: string; flags: Mark[]; names: Record<string, string>; extra?: string };

export function Desk({ jobs }: { jobs: Job[] }) {
  const [at, setAt] = useState(0);
  const [log, setLog] = useState<Record<string, Decision>>({});
  useEffect(() => setLog(loadDesk()), []);
  const job = jobs[at];
  const done = useMemo(() => jobs.filter((j) => log[j.id]).length, [jobs, log]);
  const go = (d: number) => setAt((a) => Math.min(jobs.length - 1, Math.max(0, a + d)));
  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest("input, textarea, select") || e.metaKey || e.ctrlKey || e.altKey) return;
      if (e.key === "j") go(1);
      if (e.key === "k") go(-1);
    };
    addEventListener("keydown", k);
    return () => removeEventListener("keydown", k);
  });
  const save = () => {
    const blob = new Blob([JSON.stringify(jobs.filter((j) => log[j.id]).map((j) => ({ id: j.id, ...log[j.id], path: undefined })), null, 1)], { type: "application/json" });
    const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: "stet-decisions.json" });
    a.click();
    URL.revokeObjectURL(a.href);
  };
  return (
    <div className="grid items-start gap-6 lg:grid-cols-[300px_minmax(0,1fr)]">
      <aside className="sheet">
        <div className="flex items-baseline justify-between border-b-[1.5px] border-rule px-5 py-3"><b>{done} of {jobs.length} done</b><button type="button" className="min-h-11 font-semibold underline decoration-rule underline-offset-4 disabled:opacity-40" disabled={!done} onClick={save}>Save as JSON</button></div>
        <ol className="max-h-[300px] overflow-y-auto lg:max-h-[620px]">
          {jobs.map((j, i) => (
            <li key={j.id}>
              <button type="button" aria-current={i === at} onClick={() => setAt(i)} className={`grid w-full grid-cols-[2.2rem_1fr_22px] items-center gap-2 border-b border-form-deep px-5 py-2.5 text-left ${i === at ? "bg-form" : "hover:bg-[#fff8fa]"}`}>
                <span className="label num">{j.n}</span><span className="leading-tight"><span className="block font-semibold">{j.topic}</span><span className="block text-[0.92rem] text-soft">{j.why}</span></span>
                <span className="text-green">{log[j.id] && <Stroke kind={log[j.id].verdict === "signed" ? "pass" : "fail"} seed={j.id} label={log[j.id].verdict} />}</span>
              </button>
            </li>
          ))}
        </ol>
      </aside>
      <div className="sheet min-w-0" key={job.id}>
        <div className="flex flex-wrap items-baseline justify-between gap-x-6 border-b-[1.5px] border-rule px-5 py-3 sm:px-9"><span className="label">Question {job.n}, {job.topic}, level {job.lod}{job.asked !== job.lod ? ` (asked for ${job.asked})` : ""}</span><Link href={`/bank/${job.id}`}>Everything we have on it</Link></div>
        <div className="grid xl:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
          <div className="px-5 py-7 sm:px-9">
            {job.extra && <p className="printed mb-4 text-soft">{job.extra}</p>}
            <p className="blue q-text" dangerouslySetInnerHTML={{ __html: job.stem }} />
            <ul className="mt-4 grid gap-1.5">
              {job.options.map((o) => <li key={o.label} className="grid min-h-10 grid-cols-[34px_1fr] items-center gap-4"><Bubble>{o.label}</Bubble><span className="blue relative justify-self-start text-[1.15rem] leading-snug"><span dangerouslySetInnerHTML={{ __html: o.html }} />{o.label === job.key && <Loop />}</span></li>)}
            </ul>
            {!job.options.length && <p className="blue relative mt-4 inline-block text-[1.3rem]">{job.key}<Loop /></p>}
          </div>
          <div className="border-t-[1.5px] border-rule px-5 py-7 sm:px-9 xl:border-l-[1.5px] xl:border-t-0">
            <h2 className="mb-3 text-[1.45rem] tracking-tight">{job.flags.length ? "What the checks were unsure about" : "No marks against it"}</h2>
            <ul className="grid gap-3 text-red">
              {job.flags.map((m) => <li key={m.box} className="grid grid-cols-[26px_1fr] gap-2.5"><Stroke kind={m.status} seed={m.box} /><span><b className="block text-print">{job.names[m.box]}</b><span className="hand text-[1.1rem]">{m.note}</span></span></li>)}
              {!job.flags.length && <li className="text-print">It is here because one clean question in ten is pulled out for a person to read. That is how you find out when the checks go soft.</li>}
            </ul>
          </div>
        </div>
        <div className="border-t-[1.5px] border-rule px-5 py-7 sm:px-9"><Sign id={job.id} onDone={(d) => { setLog(loadDesk()); if (d) setTimeout(() => go(1), 1100); }} /></div>
      </div>
    </div>
  );
}
