"use client";
import { useCallback, useEffect, useRef, useState } from "react";

export type Decision = { verdict: "signed" | "returned"; reason: string; name: string; path: string; at: string };
const KEY = "stet-desk-v1";
export const REASONS = ["Key is wrong", "Two readings", "Seen before", "Too easy for its level", "Too hard for its level", "Explanation does not teach", "Language", "Outside the syllabus"];

export function loadDesk(): Record<string, Decision> {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? "{}");
  } catch {
    return {};
  }
}
export function saveDesk(d: Record<string, Decision>) {
  try {
    localStorage.setItem(KEY, JSON.stringify(d));
  } catch {
    /* private window: the page still works, it just forgets */
  }
}

/** Where a person signs, in green. Draw it or type it. */
export function Sign({ id, onDone }: { id: string; onDone?: (d: Decision | null) => void }) {
  const [done, setDone] = useState<Decision | null>(null);
  const [name, setName] = useState("");
  const [path, setPath] = useState("");
  const [back, setBack] = useState(false);
  const [note, setNote] = useState("");
  const drawing = useRef(false);
  const pad = useRef<SVGSVGElement>(null);

  useEffect(() => {
    setDone(loadDesk()[id] ?? null);
    setPath("");
    setBack(false);
    setNote("");
  }, [id]);

  const at = (e: React.PointerEvent) => {
    const r = pad.current!.getBoundingClientRect();
    return `${(((e.clientX - r.left) / r.width) * 320).toFixed(1)} ${(((e.clientY - r.top) / r.height) * 90).toFixed(1)}`;
  };
  const finish = useCallback(
    (verdict: Decision["verdict"], reason = "") => {
      if (verdict === "signed" && !path && !name.trim()) {
        setNote("Sign first: draw in the box or type your initials.");
        return;
      }
      const d: Decision = { verdict, reason, name: name.trim(), path, at: new Date().toISOString() };
      saveDesk({ ...loadDesk(), [id]: d });
      setDone(d);
      setNote("");
      onDone?.(d);
    },
    [id, name, path, onDone],
  );
  const undo = () => {
    const all = loadDesk();
    delete all[id];
    saveDesk(all);
    setDone(null);
    onDone?.(null);
  };

  if (done)
    return (
      <div className="flex flex-wrap items-center gap-x-8 gap-y-3">
        {done.verdict === "signed" ? (
          <>
            <svg viewBox="0 0 320 90" className="h-[74px] w-[264px] text-green" role="img" aria-label="Signature">
              {done.path ? <path className="stroke" d={done.path} style={{ strokeWidth: 2.6 }} /> : <text x="8" y="60" className="hand" fill="currentColor" fontSize="44">{done.name}</text>}
            </svg>
            <p className="hand green text-[1.4rem]">Signed off</p>
          </>
        ) : (
          <p className="hand green text-[1.4rem]">Sent back: {done.reason.toLowerCase()}</p>
        )}
        <button type="button" className="min-h-11 font-semibold underline decoration-rule underline-offset-4" onClick={undo}>Undo</button>
      </div>
    );
  return (
    <div className="grid gap-4">
      {!back ? (
        <>
          <div className="flex flex-wrap items-end gap-5">
            <div>
              <p className="label mb-1">Draw your signature</p>
              <svg ref={pad} viewBox="0 0 320 90" className="block h-[90px] w-[320px] max-w-full cursor-crosshair touch-none border-[1.6px] border-dashed border-rule bg-white text-green" aria-label="Signature box"
                onPointerDown={(e) => { drawing.current = true; e.currentTarget.setPointerCapture(e.pointerId); const p = at(e); setPath((s) => `${s} M${p}`); }}
                onPointerMove={(e) => { if (drawing.current) { const p = at(e); setPath((s) => `${s} L${p}`); } }}
                onPointerUp={() => (drawing.current = false)} onPointerCancel={() => (drawing.current = false)}>
                <path d="M14 72 H306" stroke="#f2c4d0" strokeWidth="1.5" />
                <path className="stroke" d={path} style={{ strokeWidth: 2.6 }} />
              </svg>
            </div>
            <label className="grid gap-1"><span className="label">or type your initials</span><input type="text" value={name} maxLength={12} onChange={(e) => setName(e.target.value)} className="hand w-40 !text-[1.4rem] text-green" autoComplete="off" /></label>
          </div>
          <div className="flex flex-wrap gap-3">
            <button type="button" className="btn !border-green !bg-green" onClick={() => finish("signed")}>Sign it off</button>
            <button type="button" className="btn line" onClick={() => setBack(true)}>Send it back</button>
            {path && <button type="button" className="min-h-11 px-2 font-semibold underline decoration-rule underline-offset-4" onClick={() => setPath("")}>Clear</button>}
          </div>
        </>
      ) : (
        <div>
          <p className="mb-2 font-semibold">Why is it going back?</p>
          <div className="flex flex-wrap gap-2">
            {REASONS.map((r) => <button key={r} type="button" className="min-h-11 rounded-[3px] border-[1.6px] border-rule bg-white px-3 font-medium hover:bg-form" onClick={() => finish("returned", r)}>{r}</button>)}
            <button type="button" className="min-h-11 px-3 font-semibold underline decoration-rule underline-offset-4" onClick={() => setBack(false)}>Never mind</button>
          </div>
        </div>
      )}
      <p className="text-red" role="status">{note}</p>
    </div>
  );
}
