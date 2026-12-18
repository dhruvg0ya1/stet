"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import type { Box, Item, LogicSet, Passage, Proof } from "@/lib/types";
import { Boxes } from "./Boxes";
import { Verdict } from "./Hero";
import { Bubble, Loop, Stroke } from "./ink";
import { Pen, type Ink } from "./Pen";
import { Sign } from "./Sign";

export type Html = { stem: string; options: string[]; slips: string[]; idea: string; steps: { say: string; tex: string }[]; shortcut: string; remember: string; cards: string[]; opening: string[]; whys: string[] };
type Props = { item: Item; html: Html; boxes: Box[]; set?: LogicSet; passage?: Passage };
const HASH: Record<Ink, string> = { black: "try", blue: "working", red: "marks", green: "sign" };
const H = ({ html, className }: { html: string; className?: string }) => <span className={className} dangerouslySetInnerHTML={{ __html: html }} />;

export function Question({ item, html, boxes, set, passage }: Props) {
  const [ink, setInk] = useState<Ink>("red");
  const [choice, setChoice] = useState<string | null>(null);
  const [typed, setTyped] = useState("");
  const [sent, setSent] = useState<string | null>(null);
  const [lit, setLit] = useState<number[]>([]);
  useEffect(() => {
    const found = (Object.keys(HASH) as Ink[]).find((k) => `#${HASH[k]}` === location.hash);
    if (found) setInk(found);
  }, []);
  const press = (i: Ink) => {
    setInk(i);
    setLit([]);
    history.replaceState(null, "", `#${HASH[i]}`);
  };
  const shown = ink !== "black";
  const answered = item.format === "mcq" ? choice : sent;
  const right = item.format === "mcq" ? choice === item.key : norm(sent) === norm(item.key);
  const wide = !set && !passage;
  const long = item.options.some((o) => o.text.length > 34);
  const circled = (l: string) => l === item.key && (shown || Boolean(answered));
  const keyLines = item.options.find((o) => o.label === item.key)?.lines ?? [];

  return (
    <div className={`${ink === "red" ? "" : "noink"} grid items-start gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.06fr)]`}>
      {passage && (
        <article className="sheet px-5 py-7 sm:px-9 xl:sticky xl:top-5 xl:max-h-[calc(100vh-40px)] xl:overflow-y-auto">
          <div className="printed grid gap-4 text-[1.1rem] leading-[1.62]">
            {passage.paras.map((start, p) => (
              <p key={p}>
                {passage.sentences.slice(start, passage.paras[p + 1]).map((s, k) => {
                  const n = start + k + 1;
                  const on = lit.includes(n) || (ink === "red" && !lit.length && keyLines.includes(n));
                  return <span key={n} className={on ? "bg-[#ffe3ea] [box-decoration-break:clone]" : ""}>{shown && <sup className="mr-0.5 font-ui text-[0.62rem] font-semibold text-label">{n}</sup>}{s} </span>;
                })}
              </p>
            ))}
          </div>
          <Credit s={passage.source} note="Cut for length. Every sentence is the author's." />
        </article>
      )}
      {set && (
        <article className="sheet px-5 py-7 sm:px-9">
          <h2 className="mb-4 text-[1.7rem] tracking-tight">{set.title}</h2>
          <Setup text={set.setup} />
          <ol className="blue mt-4 grid gap-2 text-[1.12rem] leading-snug">
            {set.clues.map((c, i) => <li key={i} className={`grid grid-cols-[1.6rem_1fr] ${lit.includes(i + 1) ? "bg-[#ffe3ea]" : ""}`}><span className="label font-ui">{i + 1}</span>{c.text}</li>)}
          </ol>
        </article>
      )}
      <div className={`min-w-0 ${wide ? "contents" : "sheet"}`}>
       <div className={wide ? "sheet min-w-0 xl:sticky xl:top-5" : ""}>
        <div className="flex flex-wrap items-baseline justify-between gap-x-6 border-b-[1.5px] border-rule px-5 py-3 sm:px-9">
          <span className="label">{item.topicName}, level {item.lod}</span>
          <span className="label">{item.format === "mcq" ? "+3 if right, -1 if wrong" : "Typed answer: +3 if right, no penalty"}</span>
        </div>
        <div className="px-5 pb-8 pt-7 sm:px-9">
          <p className="blue q-text"><H html={html.stem} /></p>
          {item.paragraph && <p className="printed mt-4 max-w-[38em] text-[1.14rem] leading-relaxed">{item.paragraph}</p>}
          {item.sentences && <ol className="printed mt-4 grid gap-2.5 text-[1.12rem] leading-snug">{item.sentences.map((s, i) => <li key={i} className="grid grid-cols-[1.8rem_1fr]"><b className="font-ui text-label">{i + 1}</b>{s}</li>)}</ol>}
          {item.options.length > 0 ? (
            <ul className="mt-5 grid gap-1.5" role={ink === "black" ? "radiogroup" : undefined} aria-label={ink === "black" ? "Options" : undefined}>
              {item.options.map((o, i) => {
                const body = (
                  <>
                    <span className="relative"><Bubble on={ink === "black" && choice === o.label}>{o.label}</Bubble>{long && circled(o.label) && <span className={ink === "blue" ? "[&_svg]:text-blue" : ""}><Loop draw tight /></span>}</span>
                    <span className="min-w-0 text-left">
                      <span className="blue relative inline-block text-[1.2rem] leading-snug">
                        <H html={html.options[i]} />
                        {!long && circled(o.label) && <span className={ink === "blue" ? "[&_svg]:text-blue" : ""}><Loop draw /></span>}
                      </span>
                      {ink === "red" && (o.slip || o.why || o.case) && (
                        <span className="hand red mt-0.5 block text-[1.04rem]">
                          {o.slip ? <>You get this if you <H html={html.slips[i]} />.</> : o.why ? <H html={html.whys[i]} /> : `Breaks when ${o.case}.`}
                          {o.lines?.length ? <button type="button" className="ml-2 font-ui text-[0.92rem] font-semibold text-label underline decoration-rule" onClick={() => setLit(lit.join() === o.lines!.join() ? [] : o.lines!)}>{o.lines.length > 1 ? "lines" : "line"} {o.lines.join(", ")}</button> : null}
                        </span>
                      )}
                    </span>
                  </>
                );
                return (
                  <li key={o.label}>
                    {ink === "black" ? (
                      <button type="button" role="radio" aria-checked={choice === o.label} className="pick w-full !gap-4 py-1" onClick={() => setChoice(o.label)}>{body}</button>
                    ) : (
                      <div className="flex min-h-11 items-start gap-4 py-1">{body}</div>
                    )}
                  </li>
                );
              })}
            </ul>
          ) : ink === "black" ? (
            <form className="mt-5 flex flex-wrap items-end gap-3" onSubmit={(e) => { e.preventDefault(); if (typed.trim()) setSent(typed.trim()); }}>
              <label className="grid gap-1"><span className="label">Type the answer{item.unit ? ` (${item.unit})` : ""}</span><input type="text" inputMode="numeric" value={typed} onChange={(e) => setTyped(e.target.value)} className="w-44" autoComplete="off" /></label>
              <button className="btn">Check it</button>
            </form>
          ) : (
            <p className="blue relative mt-5 inline-block text-[1.35rem]">{item.key}{item.unit ? ` ${item.unit}` : ""}<span className={ink === "blue" ? "[&_svg]:text-blue" : ""}><Loop draw /></span></p>
          )}
          {ink === "red" && item.slips.length > 0 && (
            <div className="hand red mt-4 grid gap-1 text-[1.04rem]">{item.slips.map((s, i) => <p key={i}>{s.text} is what you type if you <H html={html.slips[i]} />.</p>)}</div>
          )}
          {ink === "black" && <Feedback item={item} html={html} answered={answered} right={right} more={() => press("blue")} />}
        </div>
       </div>
       <div className={wide ? "sheet min-w-0" : ""}>
        <div className={`${wide ? "" : "border-t-[1.5px]"} border-rule bg-[#fffafb] px-5 py-5 sm:px-9`}><Pen single on={[ink]} press={press} label="Whose ink to show" names={{ black: "Try it", blue: "Working", red: "Marks", green: "Sign" }} /></div>
        {ink === "blue" && <Working item={item} html={html} set={set} light={setLit} />}
        {ink === "red" && <Marks item={item} html={html} boxes={boxes} />}
        {ink === "green" && (
          <div className="border-t-[1.5px] border-rule px-5 py-8 sm:px-9">
            <h2 className="mb-2 text-[1.7rem] tracking-tight">Your name goes on it last</h2>
            <p className="mb-6 max-w-[38em]">Checks can say a question is sound. Only a teacher can say it is worth a student's three minutes. Signatures stay in this browser.</p>
            <Sign id={item.id} />
          </div>
        )}
        {ink === "black" && wide && <p className="border-t-[1.5px] border-rule px-5 py-7 text-[1.1rem] sm:px-9">Darken a circle on the question and the red pen will answer. If you pick a wrong option it can tell you which mistake leads there, because each wrong option was made by running that mistake.</p>}
       </div>
      </div>
    </div>
  );
}

const norm = (s: string | null) => (s ?? "").replace(/[,\s]/g, "").replace(/^0+(?=\d)/, "").toLowerCase();

export function Setup({ text }: { text: string }) {
  const blocks = text.split("\n\n");
  return (
    <div className="blue grid gap-4 text-[1.12rem] leading-[1.5]">
      {blocks.map((b, i) =>
        b.includes(" | ") ? (
          <div key={i} className="scroll-x" tabIndex={0} role="group" aria-label="Scrolls sideways on a narrow screen"><table className="num w-max text-center"><tbody>{b.split("\n").map((r, k) => <tr key={k}>{r.split("|").map((c, j) => (k === 0 || j === 0 ? <th key={j} className="border-[1.5px] border-rule px-4 py-1.5 font-semibold">{c.trim()}</th> : <td key={j} className="border-[1.5px] border-rule px-4 py-1.5">{c.trim()}</td>))}</tr>)}</tbody></table></div>
        ) : (
          <p key={i}>{b}</p>
        ),
      )}
    </div>
  );
}

function Credit({ s, note }: { s: Passage["source"]; note: string }) {
  return <p className="mt-6 border-t-[1.5px] border-rule pt-3 text-[0.96rem] text-soft">From <a href={s.url}>{s.title}</a> by {s.author}, {s.publication}, {s.licence}. {note}</p>;
}

function Feedback({ item, html, answered, right, more }: { item: Item; html: Html; answered: string | null; right: boolean; more: () => void }) {
  const start = useRef(0);
  const [took, setTook] = useState(0);
  useEffect(() => { start.current = Date.now(); }, []);
  useEffect(() => { if (answered) setTook(Math.round((Date.now() - start.current) / 1000)); }, [answered]);
  if (!answered) return <p className="mt-5 text-soft">{item.seconds ? `A well prepared student takes about ${item.seconds < 100 ? `${item.seconds} seconds` : `${Math.round(item.seconds / 30) / 2} minutes`}.` : "Darken one circle."}</p>;
  const i = item.options.findIndex((o) => o.label === answered);
  const slipAt = item.slips.findIndex((s) => norm(s.text) === norm(answered));
  const why = right ? null : i >= 0 ? (item.options[i].slip ? `That is what you get if you ${html.slips[i]}.` : html.whys[i] || (item.options[i].case ? `It breaks when ${item.options[i].case}.` : "")) : slipAt >= 0 ? `That is what you get if you ${html.slips[slipAt]}.` : "That is not it, and it is not one of the usual slips either.";
  return (
    <div className="mt-6 flex items-start gap-4 text-red" role="status" key={answered}>
      <span className="w-11 flex-none"><Stroke kind={right ? "pass" : "fail"} draw seed={answered} /></span>
      <div className="hand text-[1.3rem]">
        <p className="write">{right ? "Right." : <H html={why ?? ""} />}</p>
        <p className="font-ui mt-1 text-[1.02rem] text-print">{took > 1 ? `You took ${took} seconds. ` : ""}<button type="button" className="font-semibold underline decoration-rule underline-offset-4" onClick={more}>Read the working</button></p>
      </div>
    </div>
  );
}

function Working({ item, html, set, light }: { item: Item; html: Html; set?: LogicSet; light: (n: number[]) => void }) {
  const total = html.steps.length;
  const [upto, setUpto] = useState(total);
  useEffect(() => {
    if (upto >= total) return;
    const t = setTimeout(() => setUpto((u) => u + 1), 2100);
    return () => clearTimeout(t);
  }, [upto, total]);
  const uses = (u?: number[]) => u?.length ? <button type="button" className="ml-2 whitespace-nowrap font-ui text-[0.92rem] font-semibold text-label underline decoration-rule" onClick={() => light(u)}>clue{u.length > 1 ? "s" : ""} {u.join(", ")}</button> : null;
  return (
    <div className="blue border-t-[1.5px] border-rule px-5 py-8 text-[1.14rem] leading-[1.5] sm:px-9">
      {html.idea && <p className="mb-6 max-w-[36em] text-[1.3rem] leading-snug"><H html={html.idea} /></p>}
      {set && (
        <details className="mb-6" open={item.id.endsWith("-1")}>
          <summary className="cursor-pointer font-ui font-semibold text-print">Before the questions: what the clues give you</summary>
          <ol className="mt-3 grid gap-2.5">{set.opening.map((s, i) => <li key={i} className="grid grid-cols-[1.7rem_1fr]"><span className="label font-ui">{i + 1}</span><span><H html={html.opening[i]} />{uses(s.uses)}</span></li>)}</ol>
        </details>
      )}
      <ol className="grid max-w-[44em] gap-5">
        {html.steps.slice(0, Math.max(upto, 1)).map((s, i) => (
          <li key={i} className={upto < total || total === 0 ? "write" : ""}>
            <H html={s.say} />{uses(item.solution.steps[i]?.uses)}
            {s.tex && <span className="mt-1.5 block overflow-x-auto pl-5 text-[1.12em]"><H html={s.tex} /></span>}
          </li>
        ))}
      </ol>
      {total > 2 && <button type="button" className="mt-5 min-h-11 font-ui font-semibold text-print underline decoration-rule underline-offset-4" onClick={() => setUpto(upto < total ? total : 1)}>{upto < total ? "Show it all" : "Play it one line at a time"}</button>}
      {html.shortcut && upto >= total && <p className="mt-6 max-w-[40em] border-t-[1.5px] border-rule pt-5"><b className="font-ui text-print">On exam day: </b><H html={html.shortcut} /></p>}
      {html.remember && upto >= total && <p className="mt-4 max-w-[40em]"><b className="font-ui text-print">Carry this: </b><H html={html.remember} /></p>}
      <p className="mt-6 font-ui text-[0.98rem] text-soft">Written by {item.writer}. The model names the numbers and the engine fills them in, so no figure here was typed by the model.</p>
    </div>
  );
}

function Marks({ item, html, boxes }: { item: Item; html: Html; boxes: Box[] }) {
  return (
    <div className="border-t-[1.5px] border-rule">
      <div className="scroll-x" tabIndex={0} role="group" aria-label="Scrolls sideways on a narrow screen"><div className="min-w-[520px] [&_.nm]:text-[0.8rem]"><Boxes boxes={boxes} marks={item.marks} draw /></div></div>
      <div className="flex flex-wrap items-center gap-x-9 gap-y-2 border-b border-form-deep px-5 py-5 sm:px-9">
        <Verdict word={item.verdict} delay={800} />
        <p className="max-w-[24em] flex-1 basis-[15em] text-[1.02rem] leading-snug text-soft">
          {item.verdict === "struck" ? "One failed mark is enough to strike a question." : item.risk === 0 ? "Nothing was in doubt. The risk is 0.00." : item.verdict === "waits" ? `The doubts add up to a risk of ${item.risk.toFixed(2)}. Above 0.30 a person has to look.` : `The doubts add up to a risk of ${item.risk.toFixed(2)}. Up to 0.30 is allowed to stand.`}
        </p>
      </div>
      <dl className="grid px-5 py-6 sm:px-9">
        {boxes.map((b) => {
          const m = item.marks.find((x) => x.box === b.id);
          if (!m || m.status === "blank") return null;
          return (
            <div key={b.id} className="grid gap-x-6 gap-y-0.5 border-b border-form-deep py-3 last:border-0 sm:grid-cols-[210px_1fr]">
              <dt><b className="block">{b.name}</b><span className="block text-[0.95rem] leading-snug text-soft">{b.asks}</span></dt>
              <dd className="flex items-start gap-3 text-red"><span className="mt-0.5 w-6 flex-none"><Stroke kind={m.status} seed={b.id} /></span><span className="hand text-[1.12rem]">{m.note}</span></dd>
            </div>
          );
        })}
      </dl>
      {item.proof && (
        <div className="border-t-[1.5px] border-rule px-5 py-7 sm:px-9">
          <h2 className="!text-[1.5rem]">The proof</h2>
          <p className="mb-4 mt-1.5 max-w-[40em]">{item.proof.note}</p>
          <pre className="scroll-x border-[1.5px] border-rule bg-[#fffafb] p-4 text-[0.92rem] leading-[1.55]" tabIndex={0} role="group" aria-label="Scrolls sideways on a narrow screen"><code>{item.proof.code}</code></pre>
          <Again p={item.second} name="A second proof, by a model that saw only the printed words" />
          <Again p={item.third} name={`A third proof, by ${item.third?.model}, a model from another lab`} />
          <p className="mt-4"><Link href={`/bench?q=${item.id}`}>Change the numbers and run it yourself</Link></p>
        </div>
      )}
      <div className="grid gap-8 border-t-[1.5px] border-rule px-5 py-7 sm:px-9 lg:grid-cols-2">
        <div>
          <h2 className="mb-2 !text-[1.5rem]">Who read it blind</h2>
          <ul className="grid gap-1.5">
            {item.readers.map((r, i) => <li key={i}>{r.model} answered <b>{r.answer}</b>{r.agrees ? "" : ", which is not the key"}{r.level ? `, and called it level ${r.level}` : ""}.{r.doubt ? <span className="text-soft"> It added: {r.doubt}</span> : null}</li>)}
            {item.closedBook && <li>Without the passage, a model guessed the key {item.closedBook.right} times in {item.closedBook.of}.</li>}
            {item.cut && <li>With line{item.cut.lines.length > 1 ? "s" : ""} {item.cut.lines.join(", ")} taken out, {item.cut.still_chosen} of {item.cut.of} readers still chose the key.</li>}
          </ul>
        </div>
        {item.cards.length > 0 && (
          <div>
            <h2 className="mb-2 !text-[1.5rem]">From the reference shelf</h2>
            <ul className="grid gap-2">{item.cards.map((c, i) => <li key={c.id}><b>{c.title}.</b> <H html={html.cards[i]} /></li>)}</ul>
          </div>
        )}
      </div>
    </div>
  );
}

/** Somebody else's program for the same question, written from the print alone. */
function Again({ p, name }: { p?: Proof | null; name: string }) {
  if (!p) return null;
  return (
    <details className="mt-5">
      <summary className="cursor-pointer font-semibold">{name}</summary>
      <p className="my-3 max-w-[40em]">{p.alone ? `It knew neither the key nor the first proof. Its program returns ${p.found[0]} and nothing else, so no condition is missing from the print.` : p.ran === false ? "It knew neither the key nor the first proof." : `It knew neither the key nor the first proof. Its program returns ${p.found.join(", ") || "nothing"}${p.found.length < (p.count ?? 0) ? " and more" : ""}.`}{p.open ? ` It also noted: ${p.open}` : ""}{p.note ? ` ${p.note}` : ""}</p>
      <pre className="scroll-x border-[1.5px] border-rule bg-[#fffafb] p-4 text-[0.92rem] leading-[1.55]" tabIndex={0} role="group" aria-label="Scrolls sideways on a narrow screen"><code>{p.code}</code></pre>
    </details>
  );
}
