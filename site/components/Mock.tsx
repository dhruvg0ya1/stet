"use client";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { Bubble, Loop, Stroke } from "./ink";
import { Setup } from "./Question";

export type Q = { id: string; n: number; topic: string; level: number; format: "mcq" | "tita"; unit: string; key: string; stem: string; seconds: number; remember: string; options: { label: string; html: string; why: string }[]; slips: { text: string; why: string }[]; inSet?: boolean };
export type Paper = { set: { title: string; setup: string; clues: string[] }; questions: Q[] };
type Sheet = { answer: string; later: boolean; spent: number }[];

const LIMIT = 12 * 60;
const H = ({ html, className }: { html: string; className?: string }) => <span className={className} dangerouslySetInnerHTML={{ __html: html }} />;
const norm = (s: string) => s.replace(/[,\s]/g, "").replace(/^0+(?=\d)/, "").toLowerCase();
const clock = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
const blank = (p: Paper): Sheet => p.questions.map(() => ({ answer: "", later: false, spent: 0 }));
const bare = (s = "") => s.replace(/\.$/, "");
const LINK = "min-h-11 font-semibold underline decoration-rule underline-offset-4";

export function Mock({ papers }: { papers: Paper[] }) {
  const [no, setNo] = useState(0);
  const [stage, setStage] = useState<"cover" | "sitting" | "marked">("cover");
  const [at, setAt] = useState(0);
  const [left, setLeft] = useState(LIMIT);
  const paper = papers[no];
  const [sheet, setSheet] = useState<Sheet>(() => blank(papers[0]));
  const top = useRef<HTMLDivElement>(null);
  const put = (change: Partial<Sheet[number]>) => setSheet((s) => s.map((x, i) => (i === at ? { ...x, ...change } : x)));
  const start = (k: number) => {
    setNo(k);
    setSheet(blank(papers[k]));
    setAt(0);
    setLeft(LIMIT);
    setStage("sitting");
  };
  const finish = useCallback(() => {
    setStage("marked");
    requestAnimationFrame(() => top.current?.scrollIntoView({ block: "start" }));
  }, []);

  useEffect(() => {
    if (stage !== "sitting") return;
    const t = setInterval(() => {
      setLeft((s) => Math.max(0, s - 1));
      setSheet((s) => s.map((x, i) => (i === at ? { ...x, spent: x.spent + 1 } : x)));
    }, 1000);
    return () => clearInterval(t);
  }, [stage, at]);
  useEffect(() => { if (stage === "sitting" && left === 0) finish(); }, [left, stage, finish]);

  if (stage === "cover")
    return (
      <div className="mt-6 grid items-start gap-x-16 gap-y-9 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]">
        <div>
          <p className="lead">Six questions from the bank, twelve minutes. Get one wrong and the red pen names the mistake, because every wrong option here was made by running one.</p>
          <p className="mt-8"><button type="button" className="btn" onClick={() => start(0)}>Start the clock</button></p>
        </div>
        <div className="sheet px-6 py-7 sm:px-9">
          <h2 className="!text-[1.6rem]">On this paper</h2>
          <table className="tbl mt-4 w-full"><tbody>
            <tr><th scope="row">Quant</th><td>Four questions, one of them hard</td></tr>
            <tr><th scope="row">Logic</th><td>Two questions on one set</td></tr>
            <tr><th scope="row">Marks</th><td>+3 for a right answer, -1 for a wrong option. A wrong typed answer costs nothing</td></tr>
            <tr><th scope="row">Time</th><td>Twelve minutes. You can hand it in early</td></tr>
          </tbody></table>
        </div>
      </div>
    );

  if (stage === "marked") return <div ref={top} className="scroll-mt-6"><Marked paper={paper} sheet={sheet} used={LIMIT - left} again={() => start((no + 1) % papers.length)} /></div>;

  const q = paper.questions[at];
  const mine = sheet[at];
  const last = at === paper.questions.length - 1;
  const onward = () => (last ? undefined : setAt(at + 1));
  return (
    <div className="mt-7 grid items-start gap-5 lg:grid-cols-[minmax(0,1fr)_270px]">
      <div className="sheet min-w-0">
        <div className="flex flex-wrap items-baseline justify-between gap-x-6 border-b-[1.5px] border-rule px-5 py-3 sm:px-9"><span className="label">Question {at + 1} of {paper.questions.length}</span><span className="label">{q.format === "mcq" ? "+3 if right, -1 if wrong" : "Typed answer: +3 if right, no penalty"}</span></div>
        <div className={q.inSet ? "grid xl:grid-cols-2" : ""}>
          {q.inSet && (
            <div className="border-b-[1.5px] border-rule px-5 py-7 sm:px-9 xl:border-b-0 xl:border-r-[1.5px]">
              <h2 className="mb-3 !text-[1.5rem]">{paper.set.title}</h2>
              <Setup text={paper.set.setup} />
              <ol className="blue mt-4 grid gap-2 text-[1.08rem] leading-snug">{paper.set.clues.map((c, i) => <li key={i} className="grid grid-cols-[1.6rem_1fr]"><span className="label font-ui">{i + 1}</span>{c}</li>)}</ol>
            </div>
          )}
          <div className="px-5 pb-8 pt-7 sm:px-9">
            <p className="blue q-text"><H html={q.stem} /></p>
            {q.format === "mcq" ? (
              <div className="mt-5 grid gap-1.5" role="radiogroup" aria-label="Options">
                {q.options.map((o) => <button key={o.label} type="button" role="radio" aria-checked={mine.answer === o.label} className="pick w-full !gap-4 py-1" onClick={() => put({ answer: o.label })}><Bubble on={mine.answer === o.label}>{o.label}</Bubble><H html={o.html} className="blue text-[1.18rem]" /></button>)}
              </div>
            ) : (
              <label className="mt-5 grid w-max gap-1"><span className="label">Type the answer{q.unit ? ` (${q.unit})` : ""}</span><input key={q.id} type="text" inputMode="numeric" autoComplete="off" value={mine.answer} onChange={(e) => put({ answer: e.target.value })} className="w-44" /></label>
            )}
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-x-6 gap-y-3 border-t-[1.5px] border-rule px-5 py-5 sm:px-9">
          {last ? <button type="button" className="btn" onClick={finish}>Hand it in</button> : <button type="button" className="btn" onClick={onward}>Save and next</button>}
          <button type="button" className={LINK} onClick={() => put({ later: !mine.later })}>{mine.later ? "Unmark it" : "Mark for later"}</button>
          {mine.answer && <button type="button" className={LINK} onClick={() => put({ answer: "" })}>Clear</button>}
        </div>
      </div>
      <aside className="sheet px-6 pb-6 pt-5 lg:sticky lg:top-5" aria-label="Clock and questions">
        <p className="label">Time left</p>
        <p className={`num text-[3rem] font-bold leading-none tracking-tight ${left < 60 ? "text-red" : ""}`} role="timer">{clock(left)}</p>
        <div className="mt-6 flex flex-wrap gap-2.5">
          {paper.questions.map((x, i) => (
            <button key={x.id} type="button" onClick={() => setAt(i)} aria-current={i === at} aria-label={`Question ${i + 1}${sheet[i].answer ? ", answered" : ""}${sheet[i].later ? ", marked for later" : ""}`} className={`relative grid size-11 place-items-center rounded-full border-[1.7px] font-semibold ${sheet[i].answer ? "border-print bg-print text-white" : "border-rule bg-white text-label"} ${i === at ? "outline-2 outline-offset-3 outline-print" : ""}`}>
              {i + 1}{sheet[i].later && <span className="absolute -right-0.5 -top-0.5 size-3.5 rounded-full border-2 border-white bg-red" />}
            </button>
          ))}
        </div>
        <p className="mt-4 text-[0.96rem] leading-snug text-soft">Dark: answered. Red dot: marked for later.</p>
        {!last && <button type="button" className={`${LINK} mt-3`} onClick={finish}>Hand it in now</button>}
      </aside>
    </div>
  );
}

function Marked({ paper, sheet, used, again }: { paper: Paper; sheet: Sheet; used: number; again: () => void }) {
  const rows = paper.questions.map((q, i) => {
    const a = sheet[i].answer.trim();
    const right = Boolean(a) && norm(a) === norm(q.key);
    const why = !a || right ? "" : q.format === "mcq" ? q.options.find((o) => o.label === a)?.why || "" : q.slips.find((s) => norm(s.text) === norm(a))?.why || "That is not it, and it is not one of the usual slips either.";
    return { q, a, right, why, spent: sheet[i].spent, points: right ? 3 : a && q.format === "mcq" ? -1 : 0 };
  });
  const score = rows.reduce((s, r) => s + r.points, 0);
  const wrong = rows.filter((r) => !r.right && r.q.remember);
  const step = 420;
  return (
    <div className="mt-6">
      <div className="sheet">
        <div className="flex flex-wrap items-center justify-between gap-x-12 gap-y-6 border-b-[1.5px] border-rule px-5 py-7 sm:px-9">
          <p className="max-w-[26em] text-[1.16rem]">{rows.filter((r) => r.right).length} right, {rows.filter((r) => r.a && !r.right).length} wrong, {rows.filter((r) => !r.a).length} left blank, in {clock(used)}.</p>
          <p className="hand relative mr-5 px-8 py-1.5 text-[2.9rem] font-bold leading-none text-red"><span className="write" style={{ ["--d" as string]: `${rows.length * step}ms` }}>{score}<span className="text-[1.9rem]"> / {rows.length * 3}</span></span><Loop draw delay={rows.length * step + 350} /></p>
        </div>
        <ol>
          {rows.map((r, i) => (
            <li key={r.q.id} className="grid grid-cols-[44px_minmax(0,1fr)] gap-x-4 gap-y-3 border-b border-form-deep px-5 py-6 last:border-0 sm:px-9 lg:grid-cols-[44px_minmax(0,1.15fr)_minmax(0,1fr)] lg:gap-x-9">
              <span className="size-11 text-red"><Stroke kind={r.right ? "pass" : r.a ? "fail" : "blank"} draw delay={i * step} seed={r.q.id} label={r.right ? "Right" : r.a ? "Wrong" : "Blank"} /></span>
              <div>
                <p className="blue text-[1.08rem] leading-snug"><H html={r.q.stem} /></p>
                <p className="mt-2.5 text-[1.02rem]">{r.a ? <>You {r.q.format === "mcq" ? "chose" : "typed"} <b>{r.a}</b>{r.q.format === "mcq" && <>, <H className="font-text" html={bare(r.q.options.find((o) => o.label === r.a)?.html)} /></>}. </> : "You left it blank. "}{!r.right && <>The answer is <b>{r.q.key}</b>{r.q.format === "mcq" && <>, <H className="font-text" html={bare(r.q.options.find((o) => o.label === r.q.key)?.html)} /></>}.</>}</p>
              </div>
              <div className="col-start-2 lg:col-start-3">
                {r.why && <p className="hand red write text-[1.2rem]" style={{ ["--d" as string]: `${i * step + 250}ms` }}><H html={r.why} /></p>}
                {r.right && <p className="hand red write text-[1.2rem]" style={{ ["--d" as string]: `${i * step + 250}ms` }}>{r.spent && r.spent < r.q.seconds * 0.7 ? "Right, and quick." : "Right."}</p>}
                <p className="mt-1.5 text-[0.98rem] text-soft">{r.spent > 0 ? `You spent ${clock(r.spent)}. ` : ""}A prepared student takes about {clock(Math.round(r.q.seconds / 5) * 5)}. <Link href={`/bank/${r.q.id}#working`}>Read the working</Link></p>
              </div>
            </li>
          ))}
        </ol>
      </div>
      <div className="mt-9 grid items-start gap-x-14 gap-y-7 lg:grid-cols-[minmax(0,1fr)_auto]">
        {wrong.length > 0 && <div><h2 className="!text-[1.7rem]">Carry these into the next one</h2><ul className="blue mt-4 grid max-w-[44em] gap-2.5 text-[1.12rem]">{wrong.map((r) => <li key={r.q.id}><H html={r.q.remember} /></li>)}</ul></div>}
        <p className="flex flex-wrap gap-3"><button type="button" className="btn" onClick={again}>Sit another</button><button type="button" className="btn line" onClick={() => print()}>Print this sheet</button></p>
      </div>
    </div>
  );
}
