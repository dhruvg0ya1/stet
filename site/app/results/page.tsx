import type { Metadata } from "next";
import { Fragment } from "react";
import Link from "next/link";
import { type Lookups, Searches } from "@/components/Searches";
import lookups from "@/data/searches.json";
import { results, site } from "@/lib/data";
import { rich } from "@/lib/rich";
import type { Share } from "@/lib/types";

export const metadata: Metadata = { title: "Results", description: "What the checks catch, what they miss and what it costs, with the numbers behind each claim." };

const pct = (x: number) => `${Math.round(x * 100)}%`;
const range = (s: Share) => `${pct(s.low)} to ${pct(s.high)}`;
type Fault = Share & { name: string; ought: string; boxes: Record<string, number> };

export default function Page() {
  const f = results.faults as { all: Share; planted: number; faults: Record<string, Fault> };
  const r = results.retrieval;
  const a = results.accuracy;
  const alone = results.alone;
  const audit = results.audit;
  const level = results.level;
  const cost = results.cost;
  const missing = results.missing;
  const look = results.search as { lead: string; heads: string[]; rows: { name: string; named: boolean; best: boolean; sets: { at1: Share; at5: Share; mrr: number }[] }[]; notes: string[] };
  return (
    <>
      <section className="wrap pt-10" id="top" data-mark="Results">
        <h1>Results</h1>
        <p className="lead mt-5">Every figure on this page comes from a file in the repository and can be made again with one command. The ranges are 95% intervals. These are small samples, so read the ranges and not only the averages.</p>
      </section>

      <section className="wrap mt-16" id="faults" data-mark="Planted faults">
        <h2>Which box catches what</h2>
        <p className="lead mb-7 mt-4">{f.planted} faults were planted in questions that had passed, one at a time. {f.all.k} were stopped, or {pct(f.all.share)} ({range(f.all)}). The darker the cell, the more often that box was the one to object.</p>
        <div className="sheet scroll-x" tabIndex={0} role="group" aria-label="Scrolls sideways on a narrow screen">
          <table className="w-full min-w-[1060px] text-left">
            <thead>
              <tr className="border-b-[1.5px] border-rule">
                <th className="label px-5 py-3 font-semibold">What was done to the question</th>
                <th className="label w-[104px] px-2 py-3 text-right font-semibold">Stopped</th>
                {site.boxes.map((b) => <th key={b.id} className="label w-[78px] border-l border-form-deep px-1 py-3 text-center text-[0.86rem] font-semibold leading-tight">{b.name}</th>)}
              </tr>
            </thead>
            <tbody>
              {Object.entries(f.faults).map(([id, x]) => (
                <tr key={id} className="border-b border-form-deep last:border-0">
                  <th scope="row" className="px-5 py-2.5 font-semibold">{x.name}</th>
                  <td className={`num px-2 text-right text-[1.12rem] ${x.k < x.n ? "hand font-bold text-red" : ""}`}>{x.k} of {x.n}</td>
                  {site.boxes.map((b) => {
                    const v = x.boxes[b.id] ?? 0;
                    return <td key={b.id} className="num h-11 border-l border-form-deep text-center text-[1.17rem] font-bold" style={{ background: v ? `color-mix(in oklab, #cf1530 ${Math.round(8 + v * 92)}%, white)` : undefined, color: v > 0.6 ? "#fff" : "#17171c" }}>{v ? Math.round(v * 100) : ""}</td>;
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="mt-7 grid gap-x-16 gap-y-5 text-[1.08rem] md:grid-cols-2">
          <p><b>The weak spot is a missing condition.</b> When one phrase was cut out, the writer&apos;s proof could not see it, because it was written by someone who knew what the question was meant to say. It takes a reader who knows only what it says. {f.faults.loosened.k} of {f.faults.loosened.n} were noticed.</p>
          <p><b>The four deductions it let through were harmless.</b> In the table set, the row and column totals already force those steps, so dropping the quoted clue changed nothing. They are counted as misses all the same.</p>
        </div>
      </section>

      {missing && (
        <section className="wrap mt-24" id="missing" data-mark="Missing words">
          <h2 className="max-w-[18em]">Who notices that a phrase is gone?</h2>
          <div className="mt-7 grid items-start gap-x-14 gap-y-7 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
            <div className="sheet scroll-x px-6 py-5" tabIndex={0} role="group" aria-label="Scrolls sideways on a narrow screen">
              <table className="tbl num w-full min-w-[480px]"><thead><tr><th>Who looked</th><th>Noticed</th><th>Objected to a whole one</th></tr></thead><tbody>
                {missing.rows.map((x: { name: string; k: number; n: number; wolf?: Share }) => <tr key={x.name}><td>{x.name}</td><td className="whitespace-nowrap font-semibold">{x.k} of {x.n}</td><td>{x.wolf ? `${x.wolf.k} of ${x.wolf.n}` : ""}</td></tr>)}
              </tbody></table>
            </div>
            {missing.note && <p className="text-[1.08rem]">{missing.note}</p>}
          </div>
        </section>
      )}

      {alone && (
        <section className="wrap mt-24" id="alone" data-mark="Just asking">
          <h2 className="max-w-[18em]">What if you just ask the model?</h2>
          <p className="lead mb-7 mt-4">{alone.lead}</p>
          <div className="grid items-start gap-x-14 gap-y-7 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
            <div className="sheet scroll-x px-6 py-5" tabIndex={0} role="group" aria-label="Scrolls sideways on a narrow screen">
              <table className="tbl num w-full min-w-[480px]"><thead><tr><th>What was wrong</th><th>The model found</th><th>The checks found</th></tr></thead><tbody>
                {alone.rows.map((x: { name: string; model: number; checks: number; n: number }) => <tr key={x.name}><td>{x.name}</td><td className="whitespace-nowrap font-semibold">{x.model} of {x.n}</td><td className="whitespace-nowrap font-semibold">{x.checks} of {x.n}</td></tr>)}
                <tr><td>Nothing. Good questions objected to</td><td className="whitespace-nowrap font-semibold">{alone.good.model} of {alone.good.n}</td><td className="whitespace-nowrap font-semibold">{alone.good.checks} of {alone.good.n}</td></tr>
              </tbody></table>
            </div>
            <p className="text-[1.08rem]">{alone.note}</p>
          </div>
        </section>
      )}

      {a && (
        <section className="wrap mt-24" id="accuracy" data-mark="Accuracy">
          <h2>Are the keys right?</h2>
          <p className="lead mt-4">{a.inside}</p>
          {a.models.length > 0 && (
            <>
              <div className="mb-7 mt-4 grid max-w-[44em] gap-4 text-[1.12rem]">{a.outside.split("\n\n").map((t: string) => <p key={t.slice(0, 40)}>{t}</p>)}</div>
              <div className="sheet scroll-x px-6 py-5" tabIndex={0} role="group" aria-label="Scrolls sideways on a narrow screen">
                <table className="tbl w-full min-w-[640px]"><thead><tr><th>Examiner</th><th>Quant</th><th>Logic sets</th><th>Reading</th><th>All</th><th>Did not finish</th></tr></thead><tbody>
                  {a.models.map((m: { name: string; QA: Share; DILR: Share; VARC: Share; all: Share; unfinished: number }) => <tr key={m.name}><td className="font-semibold">{m.name}</td>{[m.QA, m.DILR, m.VARC, m.all].map((s, i) => <td key={i} className="num">{s?.n ? <>{s.k} of {s.n} <span className="text-soft">({range(s)})</span></> : "not asked"}</td>)}<td>{m.unfinished}</td></tr>)}
                </tbody></table>
              </div>
            </>
          )}
          <p className="mt-5 max-w-[48em] text-[1.08rem]">{a.note}</p>
        </section>
      )}

      <section className="wrap mt-24" id="retrieval" data-mark="Search">
        <h2>Finding the right card</h2>
        <p className="lead mb-7 mt-4">{look.lead}</p>
        <div className="grid items-start gap-x-14 gap-y-7 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
          <div className="sheet scroll-x px-6 py-5" tabIndex={0} role="group" aria-label="Scrolls sideways on a narrow screen">
            <table className="tbl num w-full min-w-[540px]">
              <thead>
                {look.heads.length > 1 && <tr><td className="!border-0 !p-0" />{look.heads.map((h) => <th key={h} colSpan={2} scope="colgroup" className="!border-0 !pb-0">{h}</th>)}</tr>}
                <tr><th>Search</th>{look.heads.map((h) => <Fragment key={h}><th>Came first</th><th>In top 5</th></Fragment>)}</tr>
              </thead>
              {[false, true].map((named) => (
                <tbody key={String(named)}>
                  <tr><th colSpan={1 + 2 * look.heads.length} scope="rowgroup" className="!pt-5 !text-print">{named ? "Cards with their other names" : "Cards as first written"}</th></tr>
                  {look.rows.filter((x) => x.named === named).map((x) => <tr key={x.name} className={x.best ? "font-bold" : ""}><td>{x.name}</td>{x.sets.map((s, i) => <Fragment key={i}><td>{pct(s.at1.share)}</td><td>{pct(s.at5.share)}</td></Fragment>)}</tr>)}
                </tbody>
              ))}
            </table>
          </div>
          <div className="grid gap-4 text-[1.08rem]">{look.notes.map((n) => <p key={n} dangerouslySetInnerHTML={{ __html: rich(n).replace(/\*([^*]+)\*/g, "<i>$1</i>") }} />)}</div>
        </div>
        <h3 id="searches" className="mb-5 mt-12 !text-[1.9rem]">Look at any of them</h3>
        <Searches {...(lookups as Lookups)} />
      </section>

      <section className="wrap mt-24" id="repeats" data-mark="Repeats">
        <h2>Finding a question in new clothes</h2>
        <p className="lead mb-7 mt-4">Each bar was set so that one genuine new question in twenty is stopped by mistake. The table shows how many planted copies each method then caught.</p>
        <div className="sheet scroll-x px-6 py-5" tabIndex={0} role="group" aria-label="Scrolls sideways on a narrow screen">
          <table className="tbl num w-full min-w-[640px]"><thead><tr><th>Method</th><th>Same numbers, reworded</th><th>New story, new numbers</th></tr></thead><tbody>
            {[["words", "Shared phrases"], ["meaning_raw", "Embeddings"], ["meaning", "Embeddings, numbers hidden"], ["behaviour", "Same numbers in, same answer out"], ["together", "Embeddings and behaviour together"]].map(([k, name]) => (
              <tr key={k} className={k === "together" ? "font-bold" : ""}><td>{name}</td>{["reworded", "retold"].map((c) => { const s = r.clones[c][k].caught as Share; return <td key={c}>{s.k} of {s.n} <span className="font-normal text-soft">({pct(s.share)})</span></td>; })}</tr>
            ))}
          </tbody></table>
        </div>
        <p className="mt-5 max-w-[48em] text-[1.08rem]">Hiding the numbers before embedding was supposed to help and made things worse. Embeddings see the story, so a question moved from a shop to a pumping station looks new to them. Feeding both the same numbers sees through it. {results.repeats}</p>
      </section>

      {results.explanations && (
        <section className="wrap mt-24" id="explanations" data-mark="Explanations">
          <h2 className="max-w-[18em]">Does the working teach anything?</h2>
          <p className="lead mb-7 mt-4">{results.explanations.lead}</p>
          <div className="grid items-start gap-x-14 gap-y-7 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
            <div className="sheet px-6 pb-5 pt-5">
              {([["First version", results.explanations.before], ["After the coach sent them back", results.explanations.after]] as [string, number[]][]).map(([name, row]) => (
                <div key={name} className="pb-5">
                  <p className="font-semibold">{name}</p>
                  <div className="mt-2 flex h-12 gap-[3px]">
                    {row.map((n, i) => (n ? <span key={i} className="grid min-w-9 place-items-center text-[1.05rem] font-bold" style={{ flex: n, background: ["#17171c", "#5b5866", "#b9a9b2", "#f2b8c6", "#cf1530"][i], color: i === 2 || i === 3 ? "#17171c" : "#fff" }} title={`${n} scored ${i}`}>{n}</span> : null))}
                  </div>
                </div>
              ))}
              <ul className="flex flex-wrap gap-x-6 gap-y-1 text-[0.95rem] text-soft">
                {([["#cf1530", "4, teaches the method"], ["#f2b8c6", "3, clear, but a reason is missing"], ["#17171c", "0, a line is false"]] as const).map(([c, t]) => <li key={t} className="flex items-center gap-2"><i className="size-3.5" style={{ background: c }} aria-hidden="true" />{t}</li>)}
              </ul>
            </div>
            <div className="grid gap-4 text-[1.08rem]"><p>{results.explanations.proof}</p><p>{results.explanations.caught}</p><p>{results.explanations.scale}</p></div>
          </div>
        </section>
      )}

      <section className="wrap mt-24" id="guessing" data-mark="Guessing">
        <h2 className="max-w-[18em]">Can it be answered without reading?</h2>
        <p className="lead mb-7 mt-4">Every reading question was put to a model that had lost the passage. Chance is one in four. Anything well above that means the options give the key away.</p>
        <div className="grid items-start gap-x-14 gap-y-7 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
          <div className="sheet px-6 pb-3 pt-5">
            {results.guessing.batches.map((b: { name: string; rows: { who: string; k: number; n: number }[] }) => (
              <div key={b.name} className="border-b-[1.5px] border-form-deep pb-5 pt-1 [&:not(:first-child)]:pt-4">
                <p className="font-semibold">{b.name}</p>
                {b.rows.map((r) => (
                  <div key={r.who} className="mt-2 grid grid-cols-[minmax(0,1fr)_5.2rem] items-center gap-x-4">
                    <span className="relative h-7 bg-form"><span className="absolute inset-y-0 left-0 bg-red" style={{ width: `${(r.k / r.n) * 100}%` }} aria-hidden="true" /><span className="absolute -inset-y-[3px] left-1/4 w-[2px] bg-print" aria-hidden="true" /></span>
                    <span className="hand red num whitespace-nowrap text-right text-[1.15rem] font-bold">{r.k} of {r.n}</span>
                    <span className="col-span-2 mt-0.5 text-[0.95rem] text-soft">{r.who}</span>
                  </div>
                ))}
              </div>
            ))}
            <p className="pt-3 text-[0.95rem] text-soft">The black line is chance.</p>
          </div>
          {results.guessing.note && <p className="text-[1.08rem]">{results.guessing.note}</p>}
        </div>
      </section>

      {level && (
        <section className="wrap mt-24" id="level" data-mark="Level">
          <h2>How hard is it, really?</h2>
          <p className="lead mb-7 mt-4">{level.lead}</p>
          <div className="grid items-start gap-x-14 gap-y-7 lg:grid-cols-[auto_minmax(0,1fr)]">
            <div className="sheet px-6 py-5">
              <table className="num text-center"><thead><tr><th className="label px-4 py-2 text-left font-semibold">Asked for</th>{[1, 2, 3].map((x) => <th key={x} className="label px-5 py-2 font-semibold">rated {x}</th>)}</tr></thead><tbody>
                {[1, 2, 3].map((x) => <tr key={x}><th className="px-4 py-2 text-left">Level {x}</th>{[1, 2, 3].map((y) => { const v = level.table[x - 1][y - 1]; return <td key={y} className="size-16 border border-form-deep text-[1.2rem] font-bold" style={{ background: v ? `color-mix(in oklab, #cf1530 ${Math.min(96, 8 + v * 4)}%, white)` : undefined, color: v > 15 ? "#fff" : undefined }}>{v}</td>; })}</tr>)}
              </tbody></table>
            </div>
            <div className="grid max-w-[40em] gap-4 text-[1.08rem]">{level.notes.map((n: string, i: number) => <p key={i} dangerouslySetInnerHTML={{ __html: rich(n) }} />)}</div>
          </div>
        </section>
      )}

      {audit && (
        <section className="wrap mt-24" id="audit" data-mark="A public bank">
          <h2 className="max-w-[18em]">Then it marked somebody else&apos;s questions</h2>
          <p className="lead mb-7 mt-4">{audit.lead}</p>
          <ul className="grid gap-4">
            {audit.examples.map((x: { id: string; question: string; options: string[]; key: string; note: string }) => (
              <li key={x.id} className="sheet grid gap-x-10 gap-y-3 px-6 py-5 lg:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]"><div><p className="printed text-[1.12rem] leading-snug">{x.question}</p><p className="mt-2.5 flex flex-wrap gap-x-5 gap-y-1 text-soft">{x.options.map((o) => <span key={o} className="whitespace-nowrap">{o}</span>)}<b className="font-semibold text-label">Printed key: {x.key}</b></p></div><p className="hand red text-[1.15rem]">{x.note}</p></li>
            ))}
          </ul>
          <p className="mt-5 max-w-[48em] text-[1.08rem]">{audit.note}</p>
        </section>
      )}

      <section className="wrap mt-24" id="struck" data-mark="Struck drafts">
        <h2>The drafts that did not make it</h2>
        <p className="lead mb-7 mt-4">Rejected drafts are kept in the bank with the reason on them. They are the best test set there is.</p>
        <ul className="sheet">
          {site.struck.slice(0, 8).map((s) => (
            <li key={`${s.brief}-${s.attempt}`} className="grid gap-x-10 gap-y-2 border-b-[1.5px] border-form-deep px-6 py-5 last:border-0 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
              <p className="blue text-[1.08rem] leading-snug" dangerouslySetInnerHTML={{ __html: rich(s.stem) }} />
              <p className="hand red text-[1.12rem]">{s.note}</p>
            </li>
          ))}
        </ul>
      </section>

      {cost && (
        <section className="wrap mt-24" id="cost" data-mark="Cost">
          <h2>What one good question costs</h2>
          <div className="mt-6 grid gap-x-16 gap-y-5 text-[1.12rem] md:grid-cols-2">{cost.lines.map((l: string, i: number) => <p key={i} dangerouslySetInnerHTML={{ __html: rich(l) }} />)}</div>
        </section>
      )}
      <p className="wrap mt-16"><Link href="/how">How the checks work, and why they are built this way</Link></p>
    </>
  );
}
