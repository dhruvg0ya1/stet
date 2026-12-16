"use client";
import { useEffect, useState } from "react";

/** The timing marks down the side of an answer sheet. Here they are also the way round the page. */
export function Track() {
  const [marks, setMarks] = useState<{ id: string; name: string }[]>([]);
  const [now, setNow] = useState("");
  useEffect(() => {
    const els = [...document.querySelectorAll<HTMLElement>("main [data-mark]")];
    setMarks(els.map((e) => ({ id: e.id, name: e.dataset.mark! })));
    const io = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting && setNow(e.target.id)), { rootMargin: "-35% 0px -60% 0px" });
    els.forEach((e) => io.observe(e));
    return () => io.disconnect();
  }, []);
  return (
    <nav className="track" aria-label="On this page">
      {marks.length
        ? marks.map((m) => (
            <a key={m.id} href={`#${m.id}`} title={m.name} aria-label={m.name} aria-current={now === m.id ? "true" : undefined}>
              <i />
            </a>
          ))
        : Array.from({ length: 9 }, (_, i) => <i key={i} />)}
    </nav>
  );
}
