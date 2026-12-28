import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { packageRoot } from "./catalog.js";

export interface Rename {
  /** The name asked for. */
  from: string;
  /** Its current name; undefined when the capability left the kit. */
  to?: string;
  /** Kit version that renamed or removed it. */
  since: string;
  note?: string;
  /** A removed name whose installed files stay in the project instead of being deleted by sync. */
  keepFiles: boolean;
}

type Entry = { to: string | null; since: string; note?: string; keepFiles?: boolean };

/** collection/renames.json: former name -> current name, or null when it was removed. */
export function readRenames(kitRoot: string = packageRoot()): Map<string, Rename> {
  const file = join(kitRoot, "collection", "renames.json");
  if (!existsSync(file)) return new Map();
  const entries = JSON.parse(readFileSync(file, "utf8")) as Record<string, Entry>;
  const resolve = (from: string, seen: string[] = []): Rename => {
    if (seen.includes(from)) throw new Error(`renames.json: "${from}" is renamed in a circle`);
    const { to, since, note, keepFiles } = entries[from];
    if (to !== null && Object.hasOwn(entries, to)) return { ...resolve(to, [...seen, from]), from };
    return { from, to: to ?? undefined, since, note, keepFiles: keepFiles === true };
  };
  return new Map(Object.keys(entries).map((from) => [from, resolve(from)]));
}

/** One line for the user, e.g. `"a" is now "b" (since 3.0.0)`. */
export function describeRename(r: Rename): string {
  const note = r.note ? `: ${r.note}` : "";
  return r.to ? `"${r.from}" is now "${r.to}" (since ${r.since})${note}` : `"${r.from}" is no longer in the kit (since ${r.since})${note}`;
}
