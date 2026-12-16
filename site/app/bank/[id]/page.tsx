import type { Metadata } from "next";
import Link from "next/link";
import { Question, type Html } from "@/components/Question";
import { item, passageOf, setOf, site } from "@/lib/data";
import { plain, rich, tex } from "@/lib/rich";

type P = { params: Promise<{ id: string }> };
export const dynamicParams = false;
export const generateStaticParams = () => site.items.map((i) => ({ id: i.id }));
export async function generateMetadata({ params }: P): Promise<Metadata> {
  const i = item((await params).id);
  return { title: `Question ${i.n}, ${i.topicName}`, description: plain(i.stem).slice(0, 155) };
}

export default async function Page({ params }: P) {
  const i = item((await params).id);
  const set = setOf(i);
  const html: Html = {
    stem: rich(i.stem), options: i.options.map((o) => rich(o.text)), slips: (i.options.length ? i.options.map((o) => o.slip ?? "") : i.slips.map((s) => s.slip)).map(rich), whys: i.options.map((o) => rich(o.why ?? "")),
    idea: rich(i.solution.idea), steps: i.solution.steps.map((s) => ({ say: rich(s.say), tex: s.tex ? tex(s.tex) : "" })), shortcut: rich(i.solution.shortcut), remember: rich(i.solution.remember), cards: i.cards.map((c) => rich(c.says)), opening: set?.opening.map((s) => rich(s.say)) ?? [],
  };
  const prev = site.items[i.n - 2];
  const next = site.items[i.n];
  return (
    <section className="wrap pt-9">
      <div className="mb-5 flex flex-wrap items-end justify-between gap-x-8 gap-y-3">
        <h1 className="!text-[clamp(2.2rem,4.6vw,3.9rem)]">Question {i.n}</h1>
        <nav className="flex flex-wrap gap-x-5 font-semibold" aria-label="Questions">
          {prev && <Link className="py-2" href={`/bank/${prev.id}`}>Question {prev.n}</Link>}
          <Link className="py-2" href="/bank">All questions</Link>
          {next && <Link className="py-2" href={`/bank/${next.id}`}>Question {next.n}</Link>}
        </nav>
      </div>
      <Question item={i} html={html} boxes={site.boxes} set={set} passage={passageOf(i)} />
    </section>
  );
}
