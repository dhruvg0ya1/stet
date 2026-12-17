"use client";
import { useState } from "react";
import type { Box, Item, Tamper } from "@/lib/types";
import { Boxes } from "./Boxes";
import { Bubble, Loop, Through } from "./ink";
import { Pen, type Ink } from "./Pen";

type Props = { item: Item; boxes: Box[]; tampers: (Tamper & { html?: string; wasHtml?: string })[]; optionHtml: string[] };

/** The front page question. It can be spoiled in six ways, and the marks that come back were made by the real checks. */
export function Hero({ item, boxes, tampers, optionHtml }: Props) {
  const [pick, setPick] = useState<string | null>(null);
  const [inks, setInks] = useState<Ink[]>(["blue", "red"]);
  const t = tampers.find((x) => x.id === pick);
  const red = inks.includes("red");
  const blue = inks.includes("blue");
  const marks = t ? t.marks : item.marks;
  const key = t?.what.key ?? item.key;
  const loud = t ? marks.filter((m) => (m.status === "fail" || m.status === "query") && m.note) : [];
  const press = (i: Ink) => setInks((s) => (s.includes(i) ? s.filter((x) => x !== i) : [...s, i]));
  const choose = (id: string | null) => {
    setPick(id);
    setInks(["blue", "red"]);
  };

  return (
    <div className={red ? "" : "noink"}>
      <div className="sheet grid lg:grid-cols-[74px_minmax(0,1fr)_292px]">
        <div className="label hidden border-r-[1.5px] border-rule pt-8 text-center lg:block">Q. {item.n}</div>
        <div className="min-w-0 px-5 pb-7 pt-7 sm:px-9">
          {t?.what.stem && t.id === "retold" ? (
            <p key="retold" className="blue q-text">{t.what.stem}</p>
          ) : (
            <p key="stem" className="blue q-text"><Stem text={item.stem} t={t} /></p>
          )}
          <ul className="mt-5 grid gap-[3px]">
            {item.options.map((o, i) => {
              const swapped = t?.id === "two-right" && t.what.option === o.label;
              const isKey = o.label === key;
              return (
                <li key={o.label} className="grid min-h-[43px] grid-cols-[34px_minmax(0,1fr)] items-center gap-x-4 sm:grid-cols-[34px_130px_minmax(0,1fr)]">
                  <Bubble>{o.label}</Bubble>
                  <span className="blue relative justify-self-start text-[1.25rem]">
                    {swapped ? (
                      <span className="inline-flex items-baseline gap-3 whitespace-nowrap">
                        <span className="relative opacity-70">{o.text}<Through draw className="text-print" /></span>
                        <span className="hand write text-print">{t.what.text}</span>
                      </span>
                    ) : (
                      <span dangerouslySetInnerHTML={{ __html: optionHtml[i] }} />
                    )}
                    {blue && isKey && t?.id !== "retold" && (t?.what.key ? <span className="text-print"><LoopBlack /></span> : <LoopBlue />)}
                  </span>
                  {red && !t && (
                    <span className="hand red write col-start-2 text-[1.06rem] sm:col-start-3" style={{ ["--d" as string]: `${500 + i * 260}ms` }}>
                      {o.slip ? `You get this if you ${o.slip}.` : firstNote(item)}
                    </span>
                  )}
                </li>
              );
            })}
          </ul>
          {t?.html && (
            <p className="blue mt-4 flex flex-wrap items-center gap-x-5 gap-y-1 text-[1.1rem]">
              <span className="text-soft">Step {t.what.step}</span>
              <span className="relative"><span dangerouslySetInnerHTML={{ __html: t.html }} />{red && <Through draw delay={200} />}</span>
            </p>
          )}
          {t && red && (
            <div className="mt-4 grid gap-1.5" aria-live="polite" key={`notes-${t.id}`}>
              {loud.slice(0, 3).map((m, i) => (
                <p key={m.box} className="hand red write text-[1.22rem]" style={{ ["--d" as string]: `${350 + i * 380}ms` }}>{m.note}</p>
              ))}
            </div>
          )}
        </div>
        <fieldset className="border-t-[1.5px] border-rule px-5 pb-6 pt-6 sm:px-7 lg:border-l-[1.5px] lg:border-t-0">
          <legend className="float-left mb-2 w-full text-[1.3rem] font-bold leading-tight tracking-tight">Now try to spoil it</legend>
          <div className="clear-both grid sm:grid-cols-2 lg:grid-cols-1" role="radiogroup" aria-label="Ways to spoil the question">
            <button type="button" role="radio" aria-checked={!pick} className="pick" onClick={() => choose(null)}><Bubble small />Leave it as it was</button>
            {tampers.map((x) => (
              <button key={x.id} type="button" role="radio" aria-checked={pick === x.id} className="pick" onClick={() => choose(x.id)}><Bubble small />{x.label}</button>
            ))}
          </div>
        </fieldset>
        <div className="grid items-stretch border-t-[1.5px] border-rule lg:col-span-3 lg:grid-cols-[minmax(0,1fr)_292px]">
          <div className="scroll-x" tabIndex={0} role="group" aria-label="Scrolls sideways on a narrow screen"><div className="min-w-[560px]">{red ? <Boxes key={pick ?? "clean"} boxes={boxes} marks={marks} draw start={t ? 120 : 900} /> : <Boxes boxes={boxes} marks={[]} />}</div></div>
          <p className="grid min-h-[72px] place-items-center border-t-[1.5px] border-rule px-4 text-center lg:border-l-[1.5px] lg:border-t-0" aria-live="polite">
            {red && <Verdict key={pick ?? "clean"} word={t ? t.verdict : item.verdict} delay={t ? 1000 : 1900} />}
          </p>
        </div>
      </div>
      <div className="mt-6 flex flex-wrap items-end justify-between gap-6">
        <Pen on={inks} press={press} label="Show or hide each author's ink" names={{ blue: "What the model wrote", red: "What the checks found" }} />
        <p className="max-w-[27em] text-soft">Take the red away and you have what most generators hand you. These marks were made by the same code that marks the whole bank.</p>
      </div>
    </div>
  );
}

const firstNote = (i: Item) => i.marks.find((m) => m.box === "key")?.note ?? "";

function Stem({ text, t }: { text: string; t?: Tamper }) {
  const cut = t?.id === "loosened" ? t.what.removed : undefined;
  let edited = false;
  return (
    <>
      {text.split(/(⟦[^⟧]*⟧)/).map((p, i) => {
        if (i % 2) {
          const v = p.slice(1, -1);
          if (t?.what.from && v === t.what.from && !edited) {
            edited = true;
            return (
              <span key={i} className="whitespace-nowrap">
                <span className="relative">{v}<Through draw className="text-print" /></span> <b className="hand write font-bold text-print">{t.what.to}</b>
              </span>
            );
          }
          return <span key={i} className="stet">{v}</span>;
        }
        const at = cut ? p.indexOf(cut) : -1;
        if (cut && at >= 0)
          return (
            <span key={i}>
              {p.slice(0, at)}
              <span className="relative whitespace-nowrap">{cut}<Through draw className="text-print" /></span>
              {p.slice(at + cut.length)}
            </span>
          );
        return <span key={i}>{p}</span>;
      })}
    </>
  );
}

const LoopBlue = () => <span className="[&_svg]:text-blue"><Loop draw delay={100} /></span>;
const LoopBlack = () => <span className="[&_svg]:text-print"><Loop draw delay={60} /></span>;

export function Verdict({ word, delay = 0 }: { word: "stands" | "waits" | "struck"; delay?: number }) {
  const style = { ["--d" as string]: `${delay}ms` };
  if (word === "stands")
    return (
      <span className="hand red write block" style={style}>
        <span className="relative block pb-2 text-[2.3rem] font-bold leading-none">stet<span className="absolute inset-x-0 bottom-0 flex justify-between">{Array.from({ length: 7 }, (_, i) => <i key={i} className="block size-[4.5px] rounded-full bg-red" />)}</span></span>
        <span className="block pt-1 text-base leading-tight">let it stand</span>
      </span>
    );
  return <span className="hand red write block text-[1.9rem] font-bold leading-none" style={style}>{word === "struck" ? "Struck out" : "Ask a person"}</span>;
}
