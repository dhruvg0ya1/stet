"use client";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import type { Box, Mark, Verdict as V } from "@/lib/types";
import { rich, tex } from "@/lib/rich";
import { Boxes } from "./Boxes";
import { Verdict } from "./Hero";
import { Bubble, Loop, Stroke } from "./ink";

type Raw = { id: string; topic: string; stem: string; params: Record<string, number | string>; options?: { text: string; expr: string; slip?: string }[]; key?: string; proof: string; [k: string]: unknown };
type Report = { marks: Mark[]; verdict: V; question: Raw; printed?: { stem: string; options?: { text: string; slip?: string }[]; key?: string; answer_text: string; solution: { idea: string; steps: { say: string; tex?: string }[] } }; problem?: string; retry?: string };
const BASE = process.env.NEXT_PUBLIC_BASE ?? "";
const H = ({ html }: { html: string }) => <span dangerouslySetInnerHTML={{ __html: html }} />;

function useEngine() {
  const worker = useRef<Worker | null>(null);
  const waiting = useRef(new Map<number, (d: { ok: boolean; out?: never; error?: string; ms?: number }) => void>());
  const n = useRef(0);
  const [state, setState] = useState<"off" | "loading" | "on">("off");
  const call = useCallback(<T,>(op: string, args: unknown[] = []) => {
    if (!worker.current) {
      worker.current = new Worker(`${BASE}/engine.js`, { type: "module" });
      worker.current.onmessage = (e) => { waiting.current.get(e.data.id)?.(e.data); waiting.current.delete(e.data.id); };
      setState("loading");
    }
    const id = ++n.current;
    return new Promise<{ out: T; ms: number }>((res, rej) => {
      waiting.current.set(id, (d) => { if (d.ok) { setState("on"); res({ out: d.out as T, ms: d.ms ?? 0 }); } else rej(new Error(d.error)); });
      worker.current!.postMessage({ id, op, args, base: BASE });
    });
  }, []);
  useEffect(() => () => worker.current?.terminate(), []);
  return { call, state };
}

const MAKERS = {
  gemini: { name: "Google Gemini", model: "gemini-3.5-flash", keys: "https://aistudio.google.com/apikey" },
  openai: { name: "OpenAI", model: "gpt-5.5-mini", keys: "https://platform.openai.com/api-keys" },
  anthropic: { name: "Anthropic", model: "claude-sonnet-5-5", keys: "https://platform.claude.com/settings/keys" },
} as const;
type Maker = keyof typeof MAKERS;

async function model(maker: Maker, name: string, key: string, ask: { system: string; prompt: string; schema: unknown }): Promise<string> {
  const post = async (url: string, headers: Record<string, string>, body: unknown) => {
    const r = await fetch(url, { method: "POST", headers: { "content-type": "application/json", ...headers }, body: JSON.stringify(body) });
    const j = await r.json();
    if (!r.ok) throw new Error(j?.error?.message ?? `The provider answered ${r.status}.`);
    return j;
  };
  if (maker === "gemini") {
    const j = await post(`https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(name)}:generateContent`, { "x-goog-api-key": key }, { systemInstruction: { parts: [{ text: ask.system }] }, contents: [{ role: "user", parts: [{ text: ask.prompt }] }], generationConfig: { responseMimeType: "application/json", responseJsonSchema: ask.schema } });
    return (j.candidates?.[0]?.content?.parts ?? []).filter((p: { thought?: boolean }) => !p.thought).map((p: { text?: string }) => p.text ?? "").join("");
  }
  if (maker === "openai") {
    const j = await post("https://api.openai.com/v1/chat/completions", { authorization: `Bearer ${key}` }, { model: name, messages: [{ role: "system", content: ask.system }, { role: "user", content: ask.prompt }], response_format: { type: "json_schema", json_schema: { name: "question", schema: ask.schema } } });
    return j.choices[0].message.content;
  }
  const j = await post("https://api.anthropic.com/v1/messages", { "x-api-key": key, "anthropic-version": "2023-06-01", "anthropic-dangerous-direct-browser-access": "true" }, { model: name, max_tokens: 12000, system: ask.system, messages: [{ role: "user", content: ask.prompt }], tools: [{ name: "answer", description: "The question.", input_schema: ask.schema }], tool_choice: { type: "tool", name: "answer" } });
  return JSON.stringify(j.content.find((b: { type: string }) => b.type === "tool_use")?.input ?? {});
}

export function Bench({ questions, boxes, topics, cards }: { questions: Raw[]; boxes: Box[]; topics: [string, string][]; cards: Record<string, string> }) {
  const { call, state } = useEngine();
  const [tab, setTab] = useState<"change" | "write">("change");
  const [q, setQ] = useState<Raw>(questions[0]);
  const [nums, setNums] = useState<Record<string, string>>({});
  const [key, setKey] = useState<string>("");
  const [proof, setProof] = useState("");
  const [open, setOpen] = useState(false);
  const [r, setR] = useState<Report | null>(null);
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  const [took, setTook] = useState(0);
  const seed = useRef(1);

  const load = useCallback((x: Raw) => {
    setQ(x);
    setNums(Object.fromEntries(Object.entries(x.params).map(([k, v]) => [k, String(v)])));
    setKey(x.key ?? "");
    setProof(x.proof);
    setR(null);
    setErr("");
  }, []);
  useEffect(() => {
    const want = new URLSearchParams(location.search).get("q");
    load(questions.find((x) => x.id === want) ?? questions.find((x) => x.id === "qa-11") ?? questions[0]);
  }, [questions, load]);

  const run = async (what: string, job: () => Promise<{ out: Report; ms: number }>) => {
    setBusy(what);
    setErr("");
    try {
      const { out, ms } = await job();
      if (out.problem && !out.printed) setErr(out.problem);
      else {
        setR(out);
        setTook(ms);
      }
      return out;
    } catch (e) {
      setErr(String(e instanceof Error ? e.message : e));
    } finally {
      setBusy("");
    }
  };
  const edited = (): Raw => ({ ...q, key: key || undefined, proof, params: Object.fromEntries(Object.entries(nums).map(([k, v]) => [k, /^-?\d+$/.test(v.trim()) ? Number(v) : v.trim()])) });
  const mark = () => run("Marking", () => call<Report>("check", [JSON.stringify(edited())]));
  const fresh = async () => {
    const out = await run("Looking for clean numbers", () => call<Report>("sibling", [JSON.stringify({ ...q, proof: q.proof, key: q.key }), seed.current++]));
    if (out?.question) {
      setNums(Object.fromEntries(Object.entries(out.question.params).map(([k, v]) => [k, String(v)])));
      setKey(out.question.key ?? "");
    }
  };

  return (
    <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)]">
      <div className="sheet min-w-0">
        <div role="tablist" aria-label="What to do" className="flex border-b-[1.5px] border-rule">
          {([["change", "Change a question"], ["write", "Write a new one"]] as const).map(([k, name]) => <button key={k} type="button" role="tab" aria-selected={tab === k} onClick={() => setTab(k)} className={`min-h-[54px] flex-1 px-4 text-[1.1rem] font-bold ${tab === k ? "bg-white" : "bg-form text-soft"} ${k === "write" ? "border-l-[1.5px] border-rule" : ""}`}>{name}</button>)}
        </div>
        {tab === "change" ? (
          <div className="grid gap-6 px-5 py-7 sm:px-8">
            <label className="grid gap-1.5"><span className="label">Question</span>
              <select value={q.id} onChange={(e) => load(questions.find((x) => x.id === e.target.value)!)}>{questions.map((x) => <option key={x.id} value={x.id}>{String(x.n)}. {String(x.name)}</option>)}</select>
            </label>
            <fieldset>
              <legend className="label mb-2">The numbers in it</legend>
              <div className="flex flex-wrap gap-3">{Object.keys(nums).map((k) => <label key={k} className="grid gap-0.5"><code className="text-soft">{k}</code><input type="text" inputMode="numeric" value={nums[k]} onChange={(e) => setNums({ ...nums, [k]: e.target.value })} className="hand w-24 !text-[1.35rem] font-bold" /></label>)}</div>
            </fieldset>
            {q.options && (
              <div role="radiogroup" aria-label="Which option is the key"><p className="label mb-1">The key</p><div className="flex gap-5">{["A", "B", "C", "D"].map((l) => <button key={l} type="button" role="radio" aria-checked={key === l} className="pick" aria-label={`Option ${l}`} onClick={() => setKey(l)}><Bubble>{l}</Bubble></button>)}</div></div>
            )}
            <div className="flex flex-wrap gap-3">
              <button type="button" className="btn" disabled={!!busy} onClick={mark}>Mark it</button>
              <button type="button" className="btn line" disabled={!!busy} onClick={fresh}>Give it fresh numbers</button>
            </div>
            <div>
              <button type="button" className="min-h-11 font-semibold underline decoration-rule underline-offset-4" aria-expanded={open} onClick={() => setOpen(!open)}>{open ? "Close the proof" : "Edit the proof"}</button>
              {open && <textarea value={proof} onChange={(e) => setProof(e.target.value)} spellCheck={false} rows={Math.min(22, proof.split("\n").length + 1)} className="mt-2 w-full !font-code !text-[0.9rem] leading-[1.5]" aria-label="Proof, in Python" />}
            </div>
          </div>
        ) : (
          <Writer topics={topics} cards={cards} call={call} run={run} busy={busy} />
        )}
        <p className="border-t-[1.5px] border-rule px-5 py-4 text-[0.98rem] text-soft sm:px-8" role="status">
          {busy ? `${busy}${state === "loading" ? ". Starting Python in your browser, about 7 MB the first time" : ""}…` : state === "on" ? "Python is running in this tab. Nothing is sent to a server." : "The first run fetches Python, about 7 MB. After that each check takes a fraction of a second."}
        </p>
      </div>
      <div className="sheet min-w-0 xl:sticky xl:top-5" aria-live="polite">
        {err && <p className="hand red px-5 py-6 text-[1.2rem] sm:px-8">{err}</p>}
        {r?.printed ? (
          <Sheet r={r} boxes={boxes} took={took} />
        ) : (
          !err && <div className="px-5 py-10 sm:px-8"><p className="blue q-text"><H html={rich(String(q.plain ?? ""))} /></p><p className="mt-6 text-soft">{tab === "change" ? "Change a number or move the key, then have it marked." : "Your question will be marked here."}</p></div>
        )}
      </div>
    </div>
  );
}

function Sheet({ r, boxes, took }: { r: Report; boxes: Box[]; took: number }) {
  const p = r.printed!;
  const loud = r.marks.filter((m) => m.status === "fail" || m.status === "query");
  const done = r.marks.filter((m) => m.status === "pass");
  return (
    <div key={JSON.stringify(r.question.params) + r.question.key + took}>
      <div className="px-5 pb-6 pt-7 sm:px-8">
        <p className="blue q-text"><H html={rich(p.stem)} /></p>
        {p.options?.length ? (
          <ul className="mt-4 grid gap-1.5">{p.options.map((o, i) => <li key={i} className="grid min-h-10 grid-cols-[34px_1fr] items-center gap-4"><Bubble>{"ABCD"[i]}</Bubble><span className="blue relative justify-self-start text-[1.18rem]"><H html={rich(o.text)} />{"ABCD"[i] === r.question.key && <span className="[&_svg]:text-blue"><Loop draw /></span>}</span></li>)}</ul>
        ) : (
          <p className="blue relative mt-4 inline-block text-[1.3rem]">{p.answer_text}<span className="[&_svg]:text-blue"><Loop draw /></span></p>
        )}
      </div>
      <div className="scroll-x border-t-[1.5px] border-rule" tabIndex={0} role="group" aria-label="Scrolls sideways on a narrow screen"><div className="min-w-[540px]"><Boxes boxes={boxes} marks={r.marks} draw /></div></div>
      <div className="grid gap-5 px-5 py-6 sm:grid-cols-[1fr_auto] sm:px-8">
        <ul className="grid content-start gap-2.5 text-red">
          {[...loud, ...done].map((m, i) => <li key={m.box} className="grid grid-cols-[24px_1fr] gap-2.5"><Stroke kind={m.status} seed={m.box} /><span className="hand write text-[1.1rem]" style={{ ["--d" as string]: `${300 + i * 140}ms` }}>{m.note}</span></li>)}
        </ul>
        <div className="grid content-start justify-items-center"><Verdict word={loud.some((m) => m.status === "fail") ? "struck" : loud.length ? "waits" : "stands"} delay={700} /></div>
      </div>
      <details className="border-t-[1.5px] border-rule px-5 py-5 sm:px-8">
        <summary className="cursor-pointer font-semibold">The working, with these numbers</summary>
        <div className="blue mt-3 grid gap-3 text-[1.1rem]"><p><H html={rich(p.solution.idea)} /></p>{p.solution.steps.map((s, i) => <p key={i}><H html={rich(s.say)} />{s.tex && <span className="mt-1 block overflow-x-auto pl-5"><H html={tex(s.tex)} /></span>}</p>)}</div>
      </details>
      <p className="px-5 pb-6 text-[0.96rem] text-soft sm:px-8">Marked in {took < 1000 ? `${Math.round(took)} milliseconds` : `${(took / 1000).toFixed(1)} seconds`}, on your machine. The second reader and the level need a model, so those two boxes stay empty here.</p>
    </div>
  );
}

function Writer({ topics, cards, call, run, busy }: { topics: [string, string][]; cards: Record<string, string>; call: ReturnType<typeof useEngine>["call"]; run: (w: string, j: () => Promise<{ out: Report; ms: number }>) => Promise<Report | undefined>; busy: string }) {
  const [maker, setMaker] = useState<Maker>("gemini");
  const [name, setName] = useState<string>(MAKERS.gemini.model);
  const [key, setKey] = useState("");
  const [topic, setTopic] = useState(topics[0][0]);
  const [skill, setSkill] = useState("");
  const [lod, setLod] = useState(2);
  const [note, setNote] = useState("");
  const go = async () => {
    if (!key.trim()) return setNote("Paste a key first. It stays in this tab and goes only to the provider.");
    setNote("");
    let out = await run("The model is writing", async () => {
      const { out: ask } = await call<{ system: string; prompt: string; schema: unknown }>("ask", [topic, skill || "your choice, as long as it makes the student think", lod, "mcq", cards[topic] ?? ""]);
      return call<Report>("take", [topic, skill, lod, "mcq", await model(maker, name.trim(), key.trim(), ask)]);
    });
    for (let n = 2; n <= 3 && out?.retry; n++) {
      const again = out.retry;
      setNote(`Draft ${n - 1} was struck. The marks have gone back to the model.`);
      out = await run(`Draft ${n}`, async () => {
        const { out: ask } = await call<{ system: string; prompt: string; schema: unknown }>("ask", [topic, skill, lod, "mcq", cards[topic] ?? ""]);
        return call<Report>("take", [topic, skill, lod, "mcq", await model(maker, name.trim(), key.trim(), { ...ask, prompt: again })]);
      });
    }
  };
  return (
    <form className="grid gap-5 px-5 py-7 sm:px-8" onSubmit={(e) => { e.preventDefault(); go(); }}>
      <p>This needs an API key of your own. Without one, <Link className="font-semibold" href="/how#watch">watch a question being written</Link> from the recording.</p>
      <label className="grid gap-1.5"><span className="label">Topic</span><select value={topic} onChange={(e) => setTopic(e.target.value)}>{topics.map(([v, n]) => <option key={v} value={v}>{n}</option>)}</select></label>
      <label className="grid gap-1.5"><span className="label">What it should test (optional)</span><input type="text" value={skill} onChange={(e) => setSkill(e.target.value)} placeholder="two discounts that look equal but are not" /></label>
      <div role="radiogroup" aria-label="Level" className="flex gap-6">{[1, 2, 3].map((l) => <button key={l} type="button" role="radio" aria-checked={lod === l} className="pick" onClick={() => setLod(l)}><Bubble small>{l}</Bubble>Level {l}</button>)}</div>
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="grid gap-1.5"><span className="label">Provider</span><select value={maker} onChange={(e) => { const m = e.target.value as Maker; setMaker(m); setName(MAKERS[m].model); }}>{Object.entries(MAKERS).map(([k, m]) => <option key={k} value={k}>{m.name}</option>)}</select></label>
        <label className="grid gap-1.5"><span className="label">Model</span><input type="text" value={name} onChange={(e) => setName(e.target.value)} spellCheck={false} /></label>
      </div>
      <label className="grid gap-1.5"><span className="label">Your API key (<a href={MAKERS[maker].keys}>get one</a>)</span><input type="password" value={key} onChange={(e) => setKey(e.target.value)} autoComplete="off" /></label>
      <p className="text-[0.98rem] text-soft">The key is not stored. It is sent to {MAKERS[maker].name} and nowhere else, and it is gone when you close the tab.</p>
      <div><button className="btn" disabled={!!busy}>Write and mark it</button></div>
      <p className="text-red" role="status">{note}</p>
    </form>
  );
}
