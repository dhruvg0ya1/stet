import type { Metadata } from "next";
import { Mock, type Paper, type Q } from "@/components/Mock";
import { site } from "@/lib/data";
import { rich } from "@/lib/rich";
import type { Item } from "@/lib/types";

export const metadata: Metadata = { title: "Sit a short paper", description: "Six CAT questions in twelve minutes. When you get one wrong, the red pen names the mistake you made." };

const pack = (i: Item): Q => ({
  id: i.id, n: i.n, topic: i.topicName, level: i.lod, format: i.format, unit: i.unit, key: i.key, stem: rich(i.stem), seconds: i.seconds ?? 120, remember: i.solution.remember ? rich(i.solution.remember) : "",
  options: i.options.map((o) => ({ label: o.label, html: rich(o.text), why: o.slip ? rich(`That is what you get if you ${o.slip}.`) : o.case ? rich(`It breaks when ${o.case}.`) : "" })),
  slips: i.slips.map((s) => ({ text: s.text, why: rich(`That is what you get if you ${s.slip}.`) })),
});

/** Four papers, dealt from the questions that stand: one easy, two middling and one hard from Quant, then two from one logic set. */
function deal(): Paper[] {
  const quant = site.items.filter((i) => i.section === "QA" && i.verdict === "stands");
  const at = (l: number) => quant.filter((i) => i.lod === l);
  const used = new Set<string>();
  const take = (pool: Item[], topics: Set<string>) => {
    const i = pool.find((x) => !used.has(x.id) && !topics.has(x.topic)) ?? pool.find((x) => !used.has(x.id));
    if (i) { used.add(i.id); topics.add(i.topic); }
    return i;
  };
  return site.sets.slice(0, 4).map((s) => {
    const topics = new Set<string>();
    const maths = [at(1), at(2), at(2), at(3)].map((p) => take(p, topics)).filter((x): x is Item => Boolean(x));
    const logic = site.items.filter((i) => i.set === s.id && i.verdict === "stands").slice(0, 2);
    return { set: { title: s.title, setup: s.setup, clues: s.clues.map((c) => c.text) }, questions: [...maths.map(pack), ...logic.map((i) => ({ ...pack(i), inSet: true }))] };
  });
}

export default function Page() {
  return (
    <section className="wrap pt-10">
      <h1>Sit a short paper</h1>
      <Mock papers={deal()} />
    </section>
  );
}
