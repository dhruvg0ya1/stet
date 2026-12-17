"use client";
import { useEffect, useRef, useState } from "react";
import type { Box, Mark } from "@/lib/types";
import { rich } from "@/lib/rich";
import { Boxes } from "./Boxes";
import { Verdict } from "./Hero";
import { Bubble, Loop, Stroke } from "./ink";

type Draft = { stem: string; options: string[]; key: string; marks: Mark[] };
export type Recording = { id: string; topic: string; skill: string; asked: number; said: string; cards: string[]; drafts: Draft[]; seconds: number; rupees: number; writer: string };

const PAUSE = 7000; // long enough to read the red before the next draft comes in
const loud = (d: Draft) => d.marks.filter((m) => m.status === "fail" || m.status === "query");
const H = ({ html }: { html: string }) => <span dangerouslySetInnerHTML={{ __html: html }} />;
const after = (ms: number) => ({ ["--d" as string]: `${ms}ms` });

/** Every draft of a question, played back in the order it was written. */
export function Watch({ runs, boxes }: { runs: Recording[]; boxes: Box[] }) {
  const [r, setR] = useState(0);
  const [at, setAt] = useState(0);
  const [take, setTake] = useState(0);
  const [on, setOn] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const run = runs[r];
  const end = run.drafts.length - 1;

  const play = (which: number) => { setR(which); setAt(0); setTake((n) => n + 1); setOn(true); };

  useEffect(() => {
    if (!on) return;
    const t = setTimeout(() => (at < end ? setAt(at + 1) : setOn(false)), at < end ? PAUSE : 3500);
    return () => clearTimeout(t);
  }, [on, at, end]);

  useEffect(() => { // the first one plays by itself when it comes into view, once
    if (matchMedia("(prefers-reduced-motion: reduce)").matches || !root.current) return;
    const eye = new IntersectionObserver(([e]) => { if (e.isIntersecting) { eye.disconnect(); setTake((n) => n + 1); setOn(true); } }, { threshold: 0.35 });
    eye.observe(root.current);
    return () => eye.disconnect();
  }, []);

  return (
    <div ref={root} className="grid items-start gap-x-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.35fr)] lg:grid-rows-[auto_1fr]">
      <div role="radiogroup" aria-label="Recordings" className="grid min-w-0 gap-1">
        {runs.map((x, i) => (
          <button key={x.id} type="button" role="radio" aria-checked={i === r} className="pick !items-start py-2" onClick={() => play(i)}>
            <Bubble />
            <span><b className="block text-[1.15rem] leading-tight">{x.topic}, level {x.asked}</b><span className="text-soft">{x.said}</span></span>
          </button>
        ))}
      </div>
      <div className="mt-5 min-w-0 lg:col-start-2 lg:row-span-2 lg:row-start-1 lg:mt-0"><Page key={`${run.id}-${at}-${take}`} d={run.drafts[at]} n={at + 1} of={run.drafts.length} boxes={boxes} /></div>
      <div className="min-w-0">
        <dl className="mt-6 grid gap-4 border-rule text-[1.05rem] lg:border-t-[1.5px] lg:pt-5">
          <div><dt className="label">What the writer was asked for</dt><dd className="mt-0.5">{run.skill[0].toUpperCase() + run.skill.slice(1)}.</dd></div>
          <div><dt className="label">Cards it was handed</dt><dd className="mt-0.5">{run.cards.join("; ")}.</dd></div>
        </dl>
        <ol className="mt-5 border-t-[1.5px] border-rule">
          {run.drafts.map((d, i) => (
            <li key={i} className="border-b border-form-deep">
              <button type="button" aria-current={i === at ? "step" : undefined} onClick={() => { setOn(false); setAt(i); }} className={`grid w-full grid-cols-[5.2rem_1fr] gap-x-3 px-3 py-3 text-left ${i === at ? "bg-white" : ""}`}>
                <b>Draft {i + 1}</b>
                <span>{i < end ? <>{loud(d)[0].note} <b>Sent back.</b></> : <b>It stands.</b>}</span>
              </button>
            </li>
          ))}
        </ol>
        <div className="mt-5 flex flex-wrap items-center gap-x-5 gap-y-3">
          <button type="button" className="btn" onClick={() => (on ? setOn(false) : play(r))}>{on ? "Stop" : "Play it again"}</button>
          <p className="text-[0.98rem] text-soft">{run.writer} wrote it. {run.seconds} seconds of model time, about ₹{run.rupees}.</p>
        </div>
      </div>
    </div>
  );
}

function Page({ d, n, of, boxes }: { d: Draft; n: number; of: number; boxes: Box[] }) {
  const last = n === of;
  const notes = loud(d);
  return (
    <div className="sheet min-w-0">
      <p className="label border-b-[1.5px] border-rule px-5 py-3 sm:px-8">Draft {n} of {of}</p>
      <div className="px-5 pb-7 pt-6 sm:px-8">
        <p className="blue q-text write" style={{ animationDuration: "1100ms" }}><H html={rich(d.stem)} /></p>
        {d.options.length ? (
          <ul className="mt-4 grid gap-1.5 sm:grid-cols-2">{d.options.map((o, i) => <li key={i} className="write grid min-h-10 grid-cols-[34px_1fr] items-center gap-4" style={after(700 + i * 120)}><Bubble>{"ABCD"[i]}</Bubble><span className="blue relative justify-self-start text-[1.18rem]"><H html={rich(o)} />{"ABCD"[i] === d.key && <span className="[&_svg]:text-blue"><Loop draw delay={1300} /></span>}</span></li>)}</ul>
        ) : (
          <p className="blue relative ml-3 mt-4 inline-block text-[1.3rem]"><span className="write block" style={after(800)}>{d.key}</span><span className="[&_svg]:text-blue"><Loop draw delay={1300} /></span></p>
        )}
      </div>
      <div className="scroll-x border-t-[1.5px] border-rule" tabIndex={0} role="group" aria-label="Scrolls sideways on a narrow screen"><div className="min-w-[540px]"><Boxes boxes={boxes} marks={d.marks} draw start={1700} /></div></div>
      <div className="grid min-h-[9.5rem] content-start gap-5 px-5 py-6 sm:grid-cols-[1fr_auto] sm:px-8">
        {notes.length ? (
          <ul className="grid content-start gap-2.5 text-red">{notes.map((m, i) => <li key={m.box} className="grid grid-cols-[24px_1fr] gap-2.5"><Stroke kind={m.status} seed={m.box} draw delay={2700 + i * 400} /><span className="hand write text-[1.15rem]" style={after(2800 + i * 400)}>{m.note}</span></li>)}</ul>
        ) : (
          <p className="hand red write text-[1.15rem]" style={after(2700)}>Nothing was in doubt.</p>
        )}
        {last ? <Verdict word="stands" delay={3000} /> : <p className="hand red write text-[1.9rem] font-bold leading-none" style={after(3500)}>Sent back</p>}
      </div>
    </div>
  );
}
