import "server-only";
import raw from "@/data/site.json";
import res from "@/data/results.json";
import type { Item, Site } from "./types";

export const site = raw as unknown as Site;
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export const results = res as any;
export const byId = new Map<string, Item>(site.items.map((i) => [i.id, i]));
export const item = (id: string) => byId.get(id)!;
export const setOf = (i: Item) => site.sets.find((s) => s.id === i.set);
export const passageOf = (i: Item) => site.passages.find((p) => p.id === i.passage);
export const REPO = "https://github.com/dhruvg0ya1/stet";
