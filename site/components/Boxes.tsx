import type { Box, Mark } from "@/lib/types";
import { Stroke } from "./ink";

const WORDS = { pass: "holds", query: "needs a look", fail: "fails", blank: "not marked" } as const;

/** The marks grid from the front of an answer book: eight boxes, one stroke in each. */
export function Boxes({ boxes, marks, draw = false, start = 0 }: { boxes: Box[]; marks: Mark[]; draw?: boolean; start?: number }) {
  return (
    <div className="boxes bg-white" role="list" aria-label="Marks">
      {boxes.map((b, i) => {
        const m = marks.find((x) => x.box === b.id);
        const s = m?.status ?? "blank";
        return (
          <div key={b.id} role="listitem" title={m?.note || b.asks}>
            <span className="nm">{b.name}</span>
            <span className="mk">
              <Stroke kind={s} seed={b.id + (m?.note.length ?? 0)} draw={draw} delay={start + i * 110} label={`${b.name}: ${WORDS[s]}`} />
            </span>
          </div>
        );
      })}
    </div>
  );
}

export function Strip({ marks }: { marks: Mark[] }) {
  return (
    <span className="strip" aria-label={marks.map((m) => `${m.box} ${WORDS[m.status]}`).join(", ")} role="img">
      {marks.map((m, i) => (
        <i key={m.box}>
          <Stroke kind={m.status} seed={m.box + i} />
        </i>
      ))}
    </span>
  );
}
