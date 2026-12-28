import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, rmdirSync, unlinkSync, writeFileSync } from "node:fs";
import { basename, dirname, join, relative, resolve, sep } from "node:path";
import { findBundle, findCapability, missingAlone, packageRoot, scanBundles, type Capability } from "../catalog.js";
import type { Provider } from "../providers.js";
import { lint } from "../portability.js";
import { describeRename, readRenames, type Rename } from "../renames.js";
import { renderCapability } from "../render.js";

export type SyncProvider = Extract<Provider, "claude" | "codex">;
export const SYNC_PROVIDERS: readonly SyncProvider[] = ["claude", "codex"];
export const LOCK_FILE = ".agentkit-lock.json";

export interface SyncOptions {
  /** Capability or bundle names to add to the project's sync set. */
  names: string[];
  /** Names to drop from the sync set; their unmodified files are removed. */
  remove?: string[];
  /** Providers this run writes; defaults to the lock file's providers, then claude and codex. Others are left alone. */
  providers?: SyncProvider[];
  /** Providers to drop from the project; their unmodified files are removed. */
  dropProviders?: SyncProvider[];
  projectRoot: string;
  /** Overwrite locally modified or unowned files instead of keeping them. */
  force?: boolean;
  dryRun?: boolean;
  kitRoot?: string;
}

interface LockEntry {
  sha256: string;
  item: string;
  provider: SyncProvider;
}

interface Lock {
  version: 1;
  kitVersion: string;
  providers: SyncProvider[];
  items: string[];
  /** Items synced to fewer providers than `providers` lists. */
  itemProviders?: Record<string, SyncProvider[]>;
  files: Record<string, LockEntry>;
}

interface Desired {
  content: Buffer;
  item: string;
  provider: SyncProvider;
}

/** The sync set: item name -> the providers it is synced to. */
type SyncSet = Map<string, Set<SyncProvider>>;

const sha256 = (data: Buffer) => createHash("sha256").update(data).digest("hex");
/** Lock paths are project-relative with forward slashes, stable across platforms. */
const lockPath = (projectRoot: string, abs: string) => relative(projectRoot, abs).split(sep).join("/");

function readLock(projectRoot: string): Lock | undefined {
  const file = join(projectRoot, LOCK_FILE);
  if (!existsSync(file)) return undefined;
  const lock = JSON.parse(readFileSync(file, "utf8")) as Lock;
  if (lock.version !== 1 || typeof lock.files !== "object") throw new Error(`${LOCK_FILE} has an unsupported format`);
  return lock;
}

function kitVersion(kitRoot: string): string {
  try {
    return JSON.parse(readFileSync(join(kitRoot, "package.json"), "utf8")).version ?? "unknown";
  } catch {
    return "unknown";
  }
}

/** Resolve a sync-set name to the skills and agents it contributes. */
function resolveItem(name: string, kitRoot: string): Capability[] | string {
  const bundle = findBundle(name, kitRoot);
  if (bundle) {
    const other = [...bundle.items.filter((i) => i.type !== "skill" && i.type !== "agent").map((i) => `${i.type} ${i.name}`), ...bundle.extras];
    if (other.length > 0) {
      console.warn(`warning: bundle "${name}" also has ${other.join(", ")}; sync covers skills and agents only — use "agentkit adopt ${name}" for the rest.`);
    }
    return bundle.items.filter((i) => i.type === "skill" || i.type === "agent");
  }
  const { match, ambiguous } = findCapability(name, kitRoot);
  if (ambiguous.length > 0) return `ambiguous name "${name}"`;
  if (!match) return `no capability or bundle named "${name}"`;
  if (match.bundle) return `"${name}" belongs to bundle "${match.bundle}"; sync the bundle instead`;
  if (match.type !== "skill" && match.type !== "agent") return `"${name}" is a ${match.type}; sync covers skills and agents only`;
  const missing = missingAlone(match, scanBundles(kitRoot));
  if (missing) console.warn(`note: ${missing}`);
  return [match];
}

/** Point the set's former names at their current ones for the providers of this run. */
function applyRenames(set: SyncSet, renames: Map<string, Rename>, providers: SyncProvider[]): void {
  for (const [name, targets] of [...set]) {
    const rename = renames.get(name);
    const moved = providers.filter((p) => targets.has(p));
    if (!rename || moved.length === 0) continue;
    console.warn(`${rename.to ? "renamed" : "removed"}: ${describeRename(rename)}`);
    for (const p of moved) targets.delete(p);
    if (targets.size === 0) set.delete(name);
    if (rename.to) set.set(rename.to, new Set([...(set.get(rename.to) ?? []), ...moved]));
  }
}

/** `.claude/skills/x/scripts/a.py` -> `.claude/skills/x`: a skill is kept or removed as a whole. */
const unitOf = (rel: string) => /^(.+?\/skills\/[^/]+)\//.exec(rel)?.[1] ?? rel;
/** The skill or agent a synced file belongs to, also when a bundle brought it. */
const capabilityOf = (rel: string) => basename(unitOf(rel)).replace(/\.(md|toml)$/, "");

function removeEmptyParents(projectRoot: string, abs: string): void {
  let dir = dirname(abs);
  while (dir.startsWith(projectRoot + sep) && dir !== projectRoot) {
    try {
      const left = readdirSync(dir);
      // Bytecode of the scripts that were just removed.
      if (left.length === 1 && left[0] === "__pycache__") rmSync(join(dir, "__pycache__"), { recursive: true });
      else if (left.length > 0) return;
      rmdirSync(dir);
    } catch {
      return;
    }
    dir = dirname(dir);
  }
}

export function sync(opts: SyncOptions): number {
  const projectRoot = resolve(opts.projectRoot);
  const kitRoot = resolve(opts.kitRoot ?? packageRoot());
  let lock: Lock | undefined;
  try {
    lock = readLock(projectRoot);
  } catch (err) {
    console.error(`sync: ${err instanceof Error ? err.message : String(err)}`);
    return 1;
  }

  const drop = opts.dropProviders ?? [];
  const clash = drop.filter((p) => opts.providers?.includes(p));
  if (clash.length > 0) {
    console.error(`sync: ${clash.join(", ")} cannot be both synced and dropped.`);
    return 1;
  }
  const known = lock && lock.providers.length > 0 ? lock.providers : [...SYNC_PROVIDERS];
  const providers = (opts.providers ?? known).filter((p) => !drop.includes(p));
  if (opts.names.length > 0 && providers.length === 0) {
    console.error(`sync: no provider is left for ${opts.names.join(", ")}. Name one with --provider.`);
    return 1;
  }
  const touched = new Set([...providers, ...drop]);
  const renames = readRenames(kitRoot);

  const set: SyncSet = new Map((lock?.items ?? []).map((n) => [n, new Set(lock?.itemProviders?.[n] ?? lock?.providers)]));
  // Names whose files stay in the project although the kit no longer has them, unless the user removes them by name.
  const abandoned = new Set([...set.keys()].filter((n) => renames.get(n)?.keepFiles && !opts.remove?.includes(n)));
  const remove = opts.remove ?? [];
  const removed = new Set<string>();
  const applyRemovals = () => {
    for (const name of remove) {
      const targets = set.get(name);
      if (!targets) continue;
      removed.add(name);
      for (const p of touched) targets.delete(p);
      if (targets.size === 0) set.delete(name);
    }
  };
  for (const name of opts.names) {
    const rename = renames.get(name);
    if (rename && !rename.to && !set.has(name)) {
      console.error(`sync: ${describeRename(rename)}.`);
      return 1;
    }
    set.set(name, new Set([...(set.get(name) ?? []), ...providers]));
  }
  // "sync --provider claude" without names brings the whole set to that provider.
  if (opts.providers && opts.names.length === 0 && remove.length === 0) {
    for (const targets of set.values()) for (const p of providers) targets.add(p);
  }
  for (const [name, targets] of [...set]) {
    for (const p of drop) targets.delete(p);
    if (targets.size === 0) set.delete(name);
  }
  // A name is removed as the lock file spells it, and again by its current name.
  applyRemovals();
  applyRenames(set, renames, providers);
  applyRemovals();
  for (const name of remove.filter((n) => !removed.has(n))) {
    const to = renames.get(name)?.to;
    console.warn(`warning: not in the sync set: ${name}${to ? ` (now "${to}")` : ""}`);
  }
  if (set.size === 0 && !lock) {
    console.error('sync: nothing to sync. Name capabilities or bundles, e.g. "agentkit sync blender-3d".');
    return 1;
  }

  const desired = new Map<string, Desired>();
  const linted = new Set<string>();
  for (const [item, targets] of set) {
    const wanted = providers.filter((p) => targets.has(p));
    if (wanted.length === 0) continue;
    const caps = resolveItem(item, kitRoot);
    if (typeof caps === "string") {
      console.error(`sync: ${caps}. Run "agentkit list" to see options.`);
      return 1;
    }
    for (const cap of caps) {
      if (!linted.has(cap.sourcePath)) {
        linted.add(cap.sourcePath);
        for (const f of lint(readFileSync(cap.sourcePath, "utf8"))) {
          console.warn(`warning: ${cap.name}:${f.line} contains "${f.token}" — review before relying on it.`);
        }
      }
      for (const provider of wanted) {
        for (const [abs, content] of renderCapability(cap, provider, projectRoot)) {
          desired.set(lockPath(projectRoot, abs), { content, item, provider });
        }
      }
    }
  }

  const files: Record<string, LockEntry> = {};
  const report = { created: [] as string[], updated: [] as string[], unchanged: 0, removed: [] as string[], kept: [] as string[] };
  const write = (rel: string, d: Desired) => {
    if (opts.dryRun) return;
    const abs = join(projectRoot, rel);
    mkdirSync(dirname(abs), { recursive: true });
    writeFileSync(abs, d.content);
  };

  for (const [rel, d] of desired) {
    const abs = join(projectRoot, rel);
    const want = sha256(d.content);
    const owned = lock?.files[rel];
    if (!existsSync(abs)) {
      write(rel, d);
      report.created.push(rel);
      files[rel] = { sha256: want, item: d.item, provider: d.provider };
      continue;
    }
    const have = sha256(readFileSync(abs));
    if (have === want) {
      report.unchanged++;
      files[rel] = { sha256: want, item: d.item, provider: d.provider };
    } else if ((owned && owned.sha256 === have) || opts.force) {
      write(rel, d);
      report.updated.push(rel);
      files[rel] = { sha256: want, item: d.item, provider: d.provider };
    } else {
      report.kept.push(`${rel} (${owned ? "modified locally" : "not created by agentkit"})`);
      if (owned) files[rel] = owned;
    }
  }

  const stale = Object.entries(lock?.files ?? {}).filter(([rel]) => !desired.has(rel));
  for (const [rel, entry] of stale.filter(([, e]) => !touched.has(e.provider))) files[rel] = entry;
  const gone = stale.filter(([rel, e]) => touched.has(e.provider) && !abandoned.has(e.item) && existsSync(join(projectRoot, rel)));
  // One edited file keeps the rest of its skill, unless the skill itself is still synced and only this file left it.
  const live = new Set([...desired.keys()].map(unitOf));
  const edited = gone.filter(([rel, e]) => !opts.force && sha256(readFileSync(join(projectRoot, rel))) !== e.sha256).map(([rel]) => rel);
  const keptUnits = new Set(edited.map(unitOf).filter((unit) => !live.has(unit)));
  for (const [rel, entry] of gone) {
    if (edited.includes(rel)) {
      const to = (renames.get(capabilityOf(rel)) ?? renames.get(entry.item))?.to;
      report.kept.push(`${rel} (modified locally; no longer synced, left in place${to ? `; move your changes to ${to}` : ""})`);
    } else if (!keptUnits.has(unitOf(rel))) {
      const abs = join(projectRoot, rel);
      if (!opts.dryRun) {
        unlinkSync(abs);
        removeEmptyParents(projectRoot, abs);
      }
      report.removed.push(rel);
    }
  }

  // A bundle brings skills under their own names, so their renames are not among the names of the sync set.
  for (const name of new Set(gone.map(([rel]) => capabilityOf(rel)))) {
    const rename = renames.get(name);
    if (rename && !lock?.items.includes(name)) console.warn(`${rename.to ? "renamed" : "removed"}: ${describeRename(rename)}`);
  }
  for (const settings of [".claude/settings.json", ".claude/settings.local.json", ".codex/hooks.json", ".codex/config.toml"]) {
    const file = join(projectRoot, settings);
    if (!existsSync(file)) continue;
    const text = readFileSync(file, "utf8");
    for (const rel of report.removed.filter((r) => text.includes(r))) {
      console.warn(`warning: ${settings} still calls ${rel}, which this sync removes; update that entry.`);
    }
  }

  const items = [...set.keys()];
  const left = [...new Set([...(lock?.providers ?? []), ...providers])].filter((p) => !drop.includes(p));
  if (!opts.dryRun) {
    const partial = Object.fromEntries([...set].filter(([, t]) => left.some((p) => !t.has(p))).map(([n, t]) => [n, left.filter((p) => t.has(p))]));
    const next: Lock = {
      version: 1, kitVersion: kitVersion(kitRoot), providers: left, items,
      ...(Object.keys(partial).length > 0 ? { itemProviders: partial } : {}), files,
    };
    writeFileSync(join(projectRoot, LOCK_FILE), JSON.stringify(next, null, 2) + "\n");
  }

  const prefix = opts.dryRun ? "[dry run] " : "";
  for (const rel of report.created) console.log(`${prefix}+ ${rel}`);
  for (const rel of report.updated) console.log(`${prefix}~ ${rel}`);
  for (const rel of report.removed) console.log(`${prefix}- ${rel}`);
  for (const rel of report.kept) console.warn(`${prefix}! kept ${rel}`);
  console.log(
    `${prefix}Synced ${items.filter((n) => providers.some((p) => set.get(n)?.has(p))).length} item(s) for ${providers.join(", ")} -> ${projectRoot}: ` +
      `${report.created.length} created, ${report.updated.length} updated, ${report.unchanged} unchanged, ` +
      `${report.removed.length} removed, ${report.kept.length} kept.`,
  );
  const others = left.filter((p) => !touched.has(p));
  if (others.length > 0) console.log(`Files for ${others.join(", ")} were left as they are; "--drop-provider ${others[0]}" removes them.`);
  if (report.kept.length > 0) console.warn("Kept files were not overwritten; review them, or rerun with --force to replace them.");
  return report.kept.length > 0 ? 1 : 0;
}
