import type { Metadata } from "next";
import { Bench } from "@/components/Bench";
import raw from "@/data/bench.json";
import { site } from "@/lib/data";

export const metadata: Metadata = { title: "Try it live", description: "Change a question, move its key or have a model write a new one, and watch the checks run in your browser." };

export default function Page() {
  const b = raw as unknown as { questions: never[]; topics: [string, string][]; cards: Record<string, string> };
  return (
    <section className="wrap pt-10">
      <h1>Try it live</h1>
      <p className="lead mb-9 mt-5">This is the same Python that marked the bank, running in your browser. Change a number and it works the answer out again. Ask for fresh numbers and you get a new question for nothing, already proved.</p>
      <Bench questions={b.questions} boxes={site.boxes} topics={b.topics} cards={b.cards} />
    </section>
  );
}
