import type { Metadata } from "next";
import Link from "next/link";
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
  const base = results.baseline;
  const audit = results.audit;
  const level = results.level;
  const cost = results.cost;
  const missing = results.missing;
  const ways = [["words", "Words (BM25)"], ["meaning", "Meaning (bge-small)"], ["both", "Both, joined by rank"]] as const;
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

      {base && (
        <section className="wrap mt-24" id="alone" data-mark="On its own word">
          <h2 className="max-w-[18em]">Asking the model to check its own work</h2>
          <p className="lead mb-7 mt-4">The cheap alternative is to ask the writer if its question is right. The same model was given {base.n} spoiled questions and {base.clean.n} good ones, with the key and the working in front of it.</p>
          <div className="grid gap-5 sm:grid-cols-2">
            {[["The model on its own", base.alone, base.cleanAlone], ["The eight boxes", base.stet, base.cleanStet]].map(([name, hit, false_]) => (
              <div key={String(name)} className="sheet px-7 py-6"><h3>{String(name)}</h3><p className="mt-3 text-[1.12rem]">Caught <b className="hand red text-[1.5rem]">{(hit as Share).k} of {(hit as Share).n}</b> faults ({range(hit as Share)}).</p><p className="mt-1 text-[1.12rem]">Objected to {(false_ as Share).k} of {(false_ as Share).n} good questions.</p></div>
            ))}
          </div>
        </section>
      )}

      {a && (
        <section className="wrap mt-24" id="accuracy" data-mark="Accuracy">
          <h2>Are the keys right?</h2>
          <p className="lead mt-4">{a.inside}</p>
          {a.models.length > 0 && (
            <>
              <p className="mb-7 mt-4 max-w-[44em] text-[1.12rem]">{a.outside}</p>
              <div className="sheet scroll-x px-6 py-5" tabIndex={0} role="group" aria-label="Scrolls sideways on a narrow screen">
                <table className="tbl w-full min-w-[640px]"><thead><tr><th>Examiner</th><th>Quant</th><th>Logic sets</th><th>Verbal</th><th>All</th></tr></thead><tbody>
                  {a.models.map((m: { name: string; QA: Share; DILR: Share; VARC: Share; all: Share }) => <tr key={m.name}><td className="font-semibold">{m.name}</td>{[m.QA, m.DILR, m.VARC, m.all].map((s, i) => <td key={i} className="num">{s?.n ? <>{s.k} of {s.n} <span className="text-soft">({range(s)})</span></> : "not asked"}</td>)}</tr>)}
                </tbody></table>
              </div>
            </>
          )}
          <p className="mt-5 max-w-[48em] text-[1.08rem]">{a.note}</p>
        </section>
      )}

      <section className="wrap mt-24" id="retrieval" data-mark="Search">
        <h2>Finding the right card</h2>
        <p className="lead mb-7 mt-4">The shelf holds {r.cards} reference cards. Each was asked for twice, once as a student&apos;s doubt and once as an exam question, by a model told not to borrow the card&apos;s words.</p>
        <div className="grid items-start gap-x-14 gap-y-7 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
          <div className="sheet scroll-x px-6 py-5" tabIndex={0} role="group" aria-label="Scrolls sideways on a narrow screen">
            <table className="tbl num w-full min-w-[520px]"><thead><tr><th>Search</th><th>First</th><th>In top 3</th><th>In top 5</th><th>MRR</th><th>nDCG@5</th></tr></thead><tbody>
              {ways.map(([k, name]) => { const s = r.shelf[k].all; return <tr key={k} className={k === "meaning" ? "font-bold" : ""}><td>{name}</td><td>{pct(s.at1.share)}</td><td>{pct(s.at3.share)}</td><td>{pct(s.at5.share)}</td><td>{s.mrr.toFixed(2)}</td><td>{s.ndcg5.toFixed(2)}</td></tr>; })}
            </tbody></table>
          </div>
          <p className="text-[1.08rem]">I expected the joined search to win, because it usually does. Here it lost a little to plain embeddings: the searches avoid the card&apos;s words on purpose, so word matching mostly adds noise. The desk uses meaning when vectors are there and words when they are not, as in your browser.</p>
        </div>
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
        <p className="mt-5 max-w-[48em] text-[1.08rem]">Hiding the numbers before embedding was supposed to help and made things worse. Embeddings see the story, so a question moved from a shop to a pumping station looks new to them. Feeding both the same numbers sees through it. The four that still got away are questions with fixed search ranges, where made-up test numbers fall outside the question.</p>
      </section>

      <section className="wrap mt-24" id="guessing" data-mark="Guessing">
        <h2 className="max-w-[18em]">Can it be answered without reading?</h2>
        <p className="lead mb-7 mt-4">Every reading question was put to a model that had lost the passage. Chance is one in four. Anything well above that means the options give the key away.</p>
        <div className="grid items-start gap-x-14 gap-y-7 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
          <ul className="sheet">
            {results.guessing.rows.map((r: { name: string; k: number; n: number }) => (
              <li key={r.name} className="border-b-[1.5px] border-form-deep px-6 py-4 last:border-0">
                <div className="flex items-baseline justify-between gap-6"><span className="font-semibold">{r.name}</span><span className="hand red num whitespace-nowrap text-[1.3rem] font-bold">{r.k} of {r.n}</span></div>
                <div className="relative mt-2 h-3 bg-form" aria-hidden="true"><span className="absolute inset-y-0 left-0 bg-red" style={{ width: `${(r.k / r.n) * 100}%` }} /><span className="absolute -inset-y-1 left-1/4 w-[2px] bg-print" /></div>
              </li>
            ))}
            <li className="px-6 py-3 text-[0.96rem] text-soft">The black line is chance.</li>
          </ul>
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
                {[1, 2, 3].map((x) => <tr key={x}><th className="px-4 py-2 text-left">Level {x}</th>{[1, 2, 3].map((y) => { const v = level.table[x - 1][y - 1]; return <td key={y} className="size-16 border border-form-deep text-[1.2rem] font-semibold" style={{ background: v ? `color-mix(in oklab, #cf1530 ${Math.min(96, 8 + v * 4)}%, white)` : undefined, color: v > 15 ? "#fff" : undefined }}>{v}</td>; })}</tr>)}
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
