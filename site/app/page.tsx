import Link from "next/link";
import { Audited } from "@/components/Audited";
import { Clues } from "@/components/Clues";
import { Hero } from "@/components/Hero";
import { Stroke } from "@/components/ink";
import { Twins } from "@/components/Twins";
import { item, results, site } from "@/lib/data";
import { rich, tex } from "@/lib/rich";
import type { Share } from "@/lib/types";

export default function Home() {
  const hero = item(site.hero.id);
  const tampers = site.hero.tampers.map((t) => ({ ...t, html: t.what.tex ? tex(t.what.tex) : undefined }));
  const set = site.sets.find((s) => s.id === "dilr-01")!;
  const setQs = site.items.filter((i) => i.set === set.id).map((i) => ({ n: i.n, href: `/bank/${i.id}` }));
  const f = results.faults as { all: Share; planted: number; faults: Record<string, Share & { name: string }> };
  const rows = Object.entries(f.faults);
  const full = rows.filter(([, r]) => r.k === r.n);
  const leaky = rows.filter(([, r]) => r.k < r.n).sort((a, b) => a[1].share - b[1].share);
  const { verdicts, questions } = site.counts;

  const guess = (results.guessing.batches as { rows: { k: number; n: number }[] }[]).flatMap((b) => b.rows);
  const last = (results.guessing.batches as { rows: { k: number; n: number }[] }[]).at(-1)!.rows;
  const left = last.reduce((a, r) => ({ k: a.k + r.k, n: a.n + r.n }), { k: 0, n: 0 });
  return (
    <>
      <section id="top" data-mark="The question" className="wrap pt-9 md:pt-12">
        <h1 className="max-w-[13.2em]">AI writes CAT questions in blue. Stet marks them in red.</h1>
        <div className="mb-8 mt-6 flex flex-wrap items-end justify-between gap-x-12 gap-y-5">
          <p className="lead">The model drafts a question. A separate program works out the answer without seeing the key, and seven more checks go over the rest. One failure and the question is struck.</p>
          <p className="flex flex-wrap gap-3">
            <Link className="btn" href="/bank">Open the bank</Link>
            <Link className="btn line" href="/mock">Sit a short paper</Link>
            <Link className="self-center font-semibold sm:px-3" href="/results">See what gets past it</Link>
          </p>
        </div>
        <Hero item={hero} boxes={site.boxes} tampers={tampers} optionHtml={hero.options.map((o) => rich(o.text))} />
      </section>

      <section id="inks" data-mark="Four inks" className="mt-24 md:mt-32">
        <div className="wrap mb-8 grid items-end gap-x-14 gap-y-4 lg:grid-cols-[1fr_1fr]">
          <h2>Every ink has an owner</h2>
          <p className="lead">At many Indian evaluation centres the examiner marks in red and the team leader goes over the script in green. Stet keeps that habit, so you can always tell who wrote what.</p>
        </div>
        <div className="grid text-white sm:grid-cols-2 xl:grid-cols-[1fr_1.35fr_1.75fr_1.15fr]">
          <div className="flex min-h-[390px] flex-col justify-between gap-10 bg-print px-7 py-9 sm:pl-[var(--edge)]">
            <h3 className="!text-[2.1rem]">Black is you</h3>
            <p className="max-w-[20em]">Darken a circle, type an answer, spoil a question. Whatever you do on these pages shows up in black.</p>
          </div>
          <div className="flex min-h-[390px] flex-col justify-between gap-10 bg-blue px-7 py-9">
            <h3 className="!text-[2.1rem]">Blue is the model</h3>
            <p className="font-text text-[1.32rem] leading-snug">“A trader buys <b className="border-b-2 border-white/60">[[q]]</b> kg of rice at Rs <b className="border-b-2 border-white/60">[[c]]</b> per kg. <b className="border-b-2 border-white/60">[[s]]</b>% of it gets spoilt…”</p>
            <p className="max-w-[26em]">It never types a number. It writes a name and the engine fills it in, so the question, the proof and the working cannot disagree about what the number was. <Link className="decoration-white/70" href="/how#watch">Watch one being written.</Link></p>
          </div>
          <div className="flex min-h-[390px] flex-col justify-between gap-8 bg-red px-7 py-9">
            <h3 className="!text-[2.1rem]">Red is the checking</h3>
            <ul className="grid gap-x-8 gap-y-2 md:grid-cols-2">
              {site.boxes.map((b) => (
                <li key={b.id} className="grid grid-cols-[24px_1fr] gap-x-2.5 leading-snug"><Stroke kind="pass" seed={b.id} /><span><b>{b.name}.</b> {b.asks}</span></li>
              ))}
            </ul>
          </div>
          <div className="flex min-h-[390px] flex-col justify-between gap-10 bg-green px-7 py-9">
            <h3 className="!text-[2.1rem]">Green is a teacher</h3>
            <svg viewBox="0 0 260 80" className="w-full max-w-[250px]" aria-hidden="true"><path className="stroke" style={{ strokeWidth: 3 }} d="M10 58 C22 14 40 8 38 34 C36 62 22 66 30 46 C42 22 58 28 54 46 C52 58 62 58 70 42 C76 30 84 34 80 48 C78 58 90 56 98 42 C104 32 112 36 106 50 C104 60 118 56 126 40 M126 40 C138 12 150 14 140 44 C136 58 150 58 160 44 C168 34 174 38 170 50 C168 60 196 54 246 30 M120 66 C160 60 200 58 236 60" /></svg>
            <p className="max-w-[22em]">Checks can say a question is sound. A person decides if it is worth a student&apos;s time. <Link className="decoration-white/70" href="/desk">{verdicts.waits ?? 0} are waiting for a signature.</Link></p>
          </div>
        </div>
      </section>

      <section id="twins" data-mark="Repeats" className="wrap mt-24 md:mt-32">
        <h2 className="max-w-[14em]">Same question, new clothes</h2>
        <p className="lead mb-9 mt-4">{site.twins.overlap < 0.01 ? "These two do not share a single phrase" : `These two share ${Math.round(site.twins.overlap * 100)}% of their phrases`}, so a text search sees two questions. Stet gives both the same numbers. When two questions always give the same answer, a student has already done the second one.</p>
        <Twins twins={site.twins} />
      </section>

      <section id="clues" data-mark="Logic sets" className="wrap mt-24 md:mt-32">
        <h2 className="max-w-[14em]">Take away a clue</h2>
        <p className="lead mb-9 mt-4">For a logic set, a solver lists every arrangement that fits the clues. A question stands only if its answer is the same in all of them. Switch a clue off and watch the set fall apart.</p>
        <Clues set={set} setup={rich(set.setup)} questions={setQs} />
        <p className="mt-4"><Link href={setQs[0].href}>Try the four questions on this set</Link></p>
      </section>

      <section id="faults" data-mark="Planted faults" className="wrap mt-24 md:mt-32">
        <div className="grid gap-x-16 gap-y-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]">
          <div>
            <h2>We planted {f.planted} faults</h2>
            <p className="lead mt-5">A checker that passes good questions has proved nothing. So each question that stood was spoiled in a known way and marked again. {f.all.k} of the {f.planted} were stopped.</p>
            <p className="mt-4 max-w-[36em]">{full.length} kinds of fault never got through: wrong keys, two right options, a number edited later, a false line in the working. The rest are on the right, with what slipped past.</p>
            <p className="mt-6"><Link className="btn" href="/results">Read the full results</Link></p>
          </div>
          <ul className="sheet self-start">
            {leaky.map(([id, r]) => (
              <li key={id} className="grid grid-cols-[1fr_auto] items-baseline gap-x-6 gap-y-1 border-b-[1.5px] border-form-deep px-6 py-4 last:border-0">
                <span className="text-[1.12rem] font-semibold">{r.name}</span>
                <span className="hand red num text-[1.35rem] font-bold">{r.k} of {r.n}</span>
                <span className="col-span-2 grid h-3 grid-flow-col gap-[2px]" aria-hidden="true">{Array.from({ length: r.n }, (_, i) => <i key={i} className={i < r.k ? "bg-red" : "border border-red bg-white"} />)}</span>
              </li>
            ))}
          </ul>
        </div>
      </section>

      {results.audit && (
        <section id="audit" data-mark="A public bank" className="wrap mt-24 md:mt-32">
          <div className="grid items-center gap-x-16 gap-y-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)]">
            <div>
              <h2>It found {results.audit.count} bad questions in a public test set</h2>
              <p className="lead mt-5">AQuA-RAT is a collection that many models are graded on. I drew {results.audit.drawn} of its test questions at random. Two models solved each one without seeing the key, and wrote a program to check themselves. Both found something wrong with {results.audit.count}. Each of those was worked out again, and all {results.audit.count} are faulty.</p>
              <p className="mt-4 max-w-[36em]">It takes nothing but the printed question and its key, so the same pass can run over a bank that students already use.</p>
              <p className="mt-6"><Link className="btn" href="/results#audit">See what was wrong</Link></p>
            </div>
            <Audited x={results.audit.examples[0]} />
          </div>
        </section>
      )}

      <section id="limits" data-mark="Limits" className="wrap mt-24 md:mt-32">
        <h2 className="max-w-[16em]">What it cannot tell you</h2>
        <div className="mt-8 grid max-w-[78rem] gap-x-16 gap-y-7 text-[1.12rem] md:grid-cols-2">
          <p><b>How hard a question is for a student.</b> The models that read these find almost everything easy. They rate {results.level.lower} of the {questions} below the level that was asked for and {results.level.higher} above it. Real levels need real attempts.</p>
          <p><b>How to write a reading question nobody can guess.</b> It can measure the leak. In the first batch a small model picked the key {guess[0].k} times in {guess[0].n} without seeing the passage. After two rewrites, models still manage it {left.k} times in {left.n}, where chance would be {Math.round(left.n / 4)}. The ones that are nearly always guessed wait for a person.</p>
          <p><b>Whether a question is any good.</b> All {questions} have been read by models and none has been signed by a teacher yet. The desk for that is built and empty.</p>
          <p><b>What it has never been shown.</b> The wording check knows the traps it was given, and the planted faults are the ones I could think of. Real mistakes will be stranger.</p>
        </div>
      </section>
    </>
  );
}
