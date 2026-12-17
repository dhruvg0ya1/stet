import type { Metadata } from "next";
import { Desk, type Job } from "@/components/Desk";
import { passageOf, setOf, site } from "@/lib/data";
import { rich } from "@/lib/rich";

export const metadata: Metadata = { title: "Sign-off desk", description: "The questions a person has to decide, riskiest first." };

export default function Page() {
  const names = Object.fromEntries(site.boxes.map((b) => [b.id, b.name]));
  const waiting = site.items.filter((i) => i.verdict === "waits").sort((a, b) => b.risk - a.risk);
  const sample = site.items.filter((i) => i.verdict === "stands" && i.n % 10 === 3);
  const jobs: Job[] = [...waiting, ...sample].map((i) => {
    const s = setOf(i);
    const p = passageOf(i);
    return {
      id: i.id, n: i.n, topic: i.topicName, lod: i.lod, asked: i.asked, verdict: i.verdict, stem: rich(i.stem), options: i.options.map((o) => ({ label: o.label, html: rich(o.text) })), key: i.key, names,
      why: i.verdict === "waits" ? i.because.map((b) => names[b].toLowerCase()).join(", ") : "one in ten, for a check",
      flags: i.verdict === "waits" ? i.marks.filter((m) => m.status === "query" || m.status === "fail") : [],
      extra: s ? `On the set “${s.title}”.` : p ? `On the passage “${p.title}”.` : i.sentences ? i.sentences.map((x, k) => `${k + 1}. ${x}`).join(" ") : i.paragraph,
    };
  });
  return (
    <section className="wrap pt-10">
      <h1>Sign-off desk</h1>
      <p className="lead mb-9 mt-5">The riskiest questions come first. Each shows what the checks were unsure about, so a reviewer spends their time on the doubt and not on arithmetic. Sign it in green or send it back with a reason.<span className="pointer-coarse:hidden"> J and K move through the pile.</span></p>
      <Desk jobs={jobs} />
    </section>
  );
}
