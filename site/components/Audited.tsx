import { Bubble, Loop, Through } from "./ink";

export type Found = { id: string; question: string; options: string[]; key: string; right?: string; note: string };

/** A question from somebody else's bank with the red pen on it. Black, because a person wrote it. */
export function Audited({ x }: { x: Found }) {
  return (
    <div className="sheet px-6 pb-8 pt-7 sm:px-9">
      <p className="printed q-text">{x.question}</p>
      <ul className="mt-5 grid gap-1.5">
        {x.options.map((o) => {
          const l = o.slice(0, 1);
          return (
            <li key={o} className="flex min-h-10 items-center gap-4">
              <Bubble>{l}</Bubble>
              <span className="printed relative text-[1.2rem]">{o.slice(1).trim()}{l === x.key && <Through />}{l === x.right && <Loop />}</span>
              {l === x.key && <span className="label">printed as the key</span>}
            </li>
          );
        })}
      </ul>
      <p className="hand red mt-5 text-[1.28rem]">{x.note}</p>
    </div>
  );
}
