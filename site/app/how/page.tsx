import type { Metadata } from "next";
import Link from "next/link";
import { type Recording, Watch } from "@/components/Watch";
import recordings from "@/data/recordings.json";
import { REPO, item, site } from "@/lib/data";
import { rich } from "@/lib/rich";

export const metadata: Metadata = { title: "How it works", description: "The path one question takes, the decisions behind it, and how a teacher should review what comes out." };

const DECISIONS: [string, string][] = [
  ["The writer cannot mark its own paper", "The model that drafts a question supplies evidence, and code decides. Code gives the same answer every time, costs nothing and leaves a proof that a teacher can run. A model is asked for an opinion only where code has none to give: reading a question cold, and judging how hard it is or how well it is explained."],
  ["The proof has to take another road", "The worked solution uses algebra. The proof searches: it walks through every candidate and keeps the ones that fit the words of the question. If two fit, the question is ambiguous, and that costs nothing to find out."],
  ["A second proof, from the print", "The author knows what the question was meant to say. So another model, which has seen neither the key nor the first proof, writes its own program from the printed words alone. If a condition is missing from the print, that program finds two answers. A third program comes from GPT-OSS 20B, a model from another lab, because one family of models can share a blind spot."],
  ["A stranger picks the wrong options", "For a reading question the writer sends six wrong options. A model that has never seen the passage ranks them, and the three it finds most convincing are the ones printed."],
  ["Proofs run in a cage", "A model's code is untrusted. It is read node by node against a short list before it runs: arithmetic, loops, functions. No imports, no files, no network, and a fixed budget of steps so an endless loop stops by itself."],
  ["Only the standard library", "The checks need nothing but Python, which is why the same files run on the command line, in CI and in your browser."],
  ["No vector database", `The shelf has ${site.counts.cards} cards and a full bank would have a few tens of thousands of questions. A plain scan answers in milliseconds at that size. The store sits behind one small class, so pgvector or Upstash can replace it when the bank grows.`],
  ["No agent framework", "The loop is write, check, send back, decide. It is forty lines that anyone can read. A framework would add a layer between the reader and the one part they most need to trust."],
  ["Everything is on tape", "Every reply from a model is saved. On each change to the code the whole bank is put together again from those replies, with no key. If a question had been edited by hand, that test would fail."],
  ["Unsure is a verdict", "A question can stand, be struck, or wait. Forcing a yes or no would hide the cases where a person is worth their time."],
];

const REVIEW: [string, string][] = [
  ["Read every question that waits", `They arrive riskiest first, with the doubt written beside them. Budget three minutes each. In this bank that is ${site.counts.verdicts.waits ?? 0} questions out of ${site.counts.questions}.`],
  ["Pull one clean question in ten", "Checks go soft over time and nobody notices. If 59 sampled questions in a row are sound, you can be 95% sure that fewer than one in twenty of the rest is faulty. One bad key in the sample stops the batch."],
  ["Mark some of them twice", "Give one in five to a second reviewer who cannot see the first decision. Keep an eye on Cohen's kappa. Below about 0.7 the two are working to different standards, and the standard needs writing down."],
  ["Turn every rejection into a test", "A question sent back becomes a planted fault with its reason attached. The next version of the checks has to catch it, so the same mistake is paid for once."],
  ["Let students have the last word", "After launch, watch three numbers for each question: how many get it right, whether strong students do better on it than weak ones, and whether any wrong option beats the key among the strong. The last one nearly always means a bad key or a second reading."],
];

export default function Page() {
  const q = item("qa-11");
  const tested = site.counts.tested;
  const topics = [...new Set(site.shelf.map((c) => c.topic))];
  const card = site.shelf.find((c) => c.id === "mix-replace") ?? site.shelf[0];
  const quant = site.items.filter((i) => i.section === "QA");
  const first = quant.filter((i) => i.attempts === 1).length;
  return (
    <>
      <section className="wrap pt-10" id="top" data-mark="The path">
        <h1>How it works</h1>
        <p className="lead mb-10 mt-5">One question, from the first line of the brief to a teacher&apos;s signature. Blue is the model, red is the checking, green is a person.</p>
        <Path />
      </section>

      <section className="wrap mt-24" id="watch" data-mark="A recording">
        <h2>Watch one being written</h2>
        <p className="lead mb-9 mt-5">Every reply from a model is kept, so these play back as they happened. {first} of the {quant.length} Quant questions passed on the first draft. The others went back with the marks on them, the way an essay does.</p>
        <Watch runs={recordings as Recording[]} boxes={site.boxes} />
      </section>

      <section className="wrap mt-24" id="numbers" data-mark="Numbers">
        <div className="grid items-start gap-x-16 gap-y-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)]">
          <div>
            <h2>The model never types a number</h2>
            <p className="lead mt-5">Most errors in generated maths are slips between places. The question says 40, the working uses 45, the key was worked out from something else.</p>
            <p className="mt-4 text-[1.08rem]">Here a number is stored once and has a name. The stem, the proof, the options and every line of working refer to the name. The wrong options are stored as calculations too, each one the result of a particular mistake. That is why they can explain themselves, and why a proved question can be reissued with new numbers at no cost.</p>
            <p className="mt-5"><Link className="btn" href="/bench?q=qa-11">Reissue this one</Link></p>
          </div>
          <div className="sheet min-w-0">
            <pre className="scroll-x blue !font-code p-6 text-[0.9rem] leading-[1.6] sm:p-8" tabIndex={0} role="group" aria-label="Scrolls sideways on a narrow screen">{`stem      "A vessel holds [[V]] litres of pure milk.
           [[a]] litres are drawn off …"
numbers   V = 80,  a = 20,  b = 40
answer    V - (V - a) * (V - b) / V
options   A  a + b              "take the two draws as
                                 plain subtraction"
          B  V - (V - a)**2 / V "use the first amount
                                 for both draws"`}</pre>
            <div className="border-t-[1.5px] border-rule p-6 sm:px-8"><p className="blue text-[1.12rem]" dangerouslySetInnerHTML={{ __html: rich(q.stem) }} /><p className="hand red mt-3 text-[1.15rem]">{q.marks[0].note}</p></div>
          </div>
        </div>
      </section>

      <section className="wrap mt-24" id="decisions" data-mark="Decisions">
        <h2>Decisions, and the reasons</h2>
        <dl className="mt-8 grid gap-x-16 md:grid-cols-2">
          {DECISIONS.map(([t, d]) => <div key={t} className="border-t-[1.5px] border-rule py-5"><dt className="text-[1.3rem] font-bold leading-tight tracking-tight">{t}</dt><dd className="mt-2 text-[1.06rem]">{d}</dd></div>)}
        </dl>
      </section>

      <section className="wrap mt-24" id="shelf" data-mark="The shelf">
        <div className="grid items-start gap-x-16 gap-y-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)]">
          <div>
            <h2>A shelf that has been checked</h2>
            <p className="lead mt-5">The model writes with reference cards in front of it: {site.counts.cards} short notes on {topics.length} topics, each with the condition people forget and the usual slips.</p>
            <p className="mt-4 text-[1.08rem]">A wrong formula on the shelf would spoil every question that leans on it. So {tested} of the cards carry a test, and the test tries the formula on two hundred sets of random numbers every time the code changes. The rest are about reading and method, and no program can test those.</p>
          </div>
          <div className="sheet px-6 py-7 sm:px-9">
            <h3 className="!text-[1.6rem]">{card.title}</h3>
            <p className="mt-3 text-[1.12rem]" dangerouslySetInnerHTML={{ __html: rich(card.says) }} />
            <p className="mt-3"><b>When: </b><span dangerouslySetInnerHTML={{ __html: rich(card.when) }} /></p>
            <p className="mt-3"><b>Usual slips: </b><span dangerouslySetInnerHTML={{ __html: rich(card.slips.join("; ")) }} />.</p>
            <p className="hand red mt-4 border-t-[1.5px] border-rule pt-3 text-[1.15rem]">Holds on 200 random cases.</p>
          </div>
        </div>
      </section>

      <section className="wrap mt-24" id="review" data-mark="Review">
        <h2>How a teacher should review</h2>
        <p className="lead mt-5">This is the plan I would start with. The <Link href="/desk">sign-off desk</Link> already does the first two.</p>
        <ol className="mt-8 grid gap-x-16 md:grid-cols-2">
          {REVIEW.map(([t, d], i) => <li key={t} className="grid grid-cols-[2.4rem_1fr] border-t-[1.5px] border-rule py-5"><span className="hand green text-[1.5rem] font-bold leading-none">{i + 1}</span><span><b className="block text-[1.3rem] leading-tight tracking-tight">{t}</b><span className="mt-2 block text-[1.06rem]">{d}</span></span></li>)}
        </ol>
      </section>

      <section className="wrap mt-24" id="next" data-mark="Next">
        <h2>What I would do next</h2>
        <div className="mt-7 grid gap-x-16 gap-y-5 text-[1.1rem] md:grid-cols-2">
          <p><b>Get real attempts.</b> Level is the weakest mark on the sheet, because models are poor judges of what a student finds hard. A few hundred attempts per question would replace the guess with a measurement.</p>
          <p><b>Go through a bank students already use.</b> The audit on the <Link href="/results#audit">results page</Link> needs only the printed question and its key, and costs about ₹1 a question. Wrong keys in old questions cost students marks today.</p>
          <p><b>Let another lab read the sets and passages.</b> GPT-OSS 20B already writes a third program for every Quant question, and it moved no key. The logic sets and passages are still read by one family of models, apart from the exam afterwards.</p>
          <p><b>Write reading questions against the right guessers.</b> Options are only as hard as the reader they were written against, and the <Link href="/results#guessing">measurements</Link> show it. The guessers that matter are students who skip the passage.</p>
        </div>
        <p className="mt-9 flex flex-wrap gap-3"><a className="btn" href={REPO}>Read the code</a><a className="btn line" href={`${REPO}/blob/main/docs/Stet.pdf`}>Read the write-up</a></p>
      </section>
    </>
  );
}

/** The path, drawn as the marks would be made. Wide screens read across, narrow ones read down. */
function Path() {
  const steps: { ink: string; name: string; text: string }[] = [
    { ink: "text-print", name: "Brief", text: "A topic, what it should test, a level." },
    { ink: "text-blue", name: "Shelf", text: "Four cards that fit the brief, and what is already in the bank." },
    { ink: "text-blue", name: "Draft", text: "Stem, options with their mistakes, working, and a separate proof." },
    { ink: "text-red", name: "Checks", text: "Code runs the proof and tests each line. Two models read it blind, and a coach reads the working." },
    { ink: "text-green", name: "Desk", text: "Anything in doubt goes to a teacher, with the doubt written down." },
    { ink: "text-print", name: "Bank", text: "It goes in with its marks, its tape and its cost." },
  ];
  return (
    <div className="sheet px-5 py-8 sm:px-9">
      <ol className="grid gap-y-7 lg:grid-cols-6">
        {steps.map((s, i) => (
          <li key={s.name} className={`relative grid grid-cols-[52px_1fr] gap-x-4 lg:block lg:pr-6 ${s.ink}`}>
            <svg viewBox="0 0 200 52" preserveAspectRatio="xMinYMid meet" className="hidden h-[52px] w-full lg:block" aria-hidden="true">
              <path className="stroke" d="M26 4 C10 4 3 14 4 27 C5 42 16 49 28 48 C43 47 50 37 49 25 C48 11 38 3 22 5" style={{ strokeWidth: 2.6 }} />
              {i < steps.length - 1 && <path className="stroke text-print" d="M62 27 C95 24 130 29 178 26 M166 18 C171 21 175 24 180 26 C175 29 171 32 167 36" opacity=".75" />}
            </svg>
            <svg viewBox="0 0 54 52" className="h-[52px] w-[52px] lg:hidden" aria-hidden="true"><path className="stroke" d="M26 4 C10 4 3 14 4 27 C5 42 16 49 28 48 C43 47 50 37 49 25 C48 11 38 3 22 5" /></svg>
            <div><h2 className="!text-[1.5rem] lg:mt-3">{s.name}</h2><p className="mt-1.5 text-print">{s.text}</p></div>
          </li>
        ))}
      </ol>
      <p className="hand red mt-7 border-t-[1.5px] border-rule pt-5 text-[1.2rem]">If a check fails, the draft goes back to the model with the marks on it. It gets three tries in all. After that the draft is struck and kept, with the reason.</p>
    </div>
  );
}
