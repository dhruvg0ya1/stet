import type { Metadata } from "next";
import { BankList } from "@/components/BankList";
import { site } from "@/lib/data";
import { plain } from "@/lib/rich";

export const metadata: Metadata = { title: "The question bank", description: "Every question, its eight marks and its verdict." };

export default function Bank() {
  const { verdicts } = site.counts;
  const rows = site.items.map((i) => ({ n: i.n, id: i.id, section: i.section, topic: i.topicName, text: plain(i.sentences ? `${i.stem} ${i.sentences?.[0] ?? ""}` : i.stem), lod: i.lod, format: i.format, verdict: i.verdict, marks: i.marks }));
  return (
    <section className="wrap pt-10">
      <h1>The bank</h1>
      <p className="lead mb-9 mt-5">{verdicts.stands} questions stand. {verdicts.waits ?? 0} wait for a person, because a check was unsure and said so. Open any of them to try it, read the working, or see every mark.</p>
      <BankList rows={rows} />
    </section>
  );
}
