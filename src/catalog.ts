import { readFileSync, readdirSync, existsSync } from "node:fs";
import { join, dirname, basename } from "node:path";
import { fileURLToPath } from "node:url";

export type CapType = "skill" | "agent" | "pipeline" | "convention";

export interface Capability {
  type: CapType;
  name: string;
  description: string;
  /** File to read (skills: their SKILL.md). */
  sourcePath: string;
  /** What to copy on adopt: the skill folder, or the single file. */
  sourceCopyPath: string;
  /** Skills are directory-based; agents, pipelines, and conventions are single files. */
  isDir: boolean;
  /** Set when this item lives inside a bundle's folder instead of the shared pool; it is adopted with its bundle. */
  bundle?: string;
}

export interface Bundle {
  name: string;
  description: string;
  /** Absolute path to the bundle folder. */
  dir: string;
  /** Absolute path to RECOMMENDS.md, if the bundle declares companions. */
  recommendsPath?: string;
  /** The bundle's own items (pipelines, conventions), then the pool items named in its bundle.json `includes`. */
  items: Capability[];
  /** Folders such as `templates/` that only `adopt` installs. */
  extras: string[];
}

/** Package root = the directory containing both `dist/` (or `src/`) and `collection/`. */
export function packageRoot(): string {
  const here = dirname(fileURLToPath(import.meta.url));
  return dirname(here);
}

function collectionDir(root: string = packageRoot()): string {
  return join(root, "collection");
}

function bundlesDir(root?: string): string {
  return join(collectionDir(root), "bundles");
}

function parseFrontmatter(text: string): Record<string, string> {
  const out: Record<string, string> = {};
  const match = /^---\r?\n([\s\S]*?)\r?\n---/.exec(text);
  if (!match) return out;
  for (const line of match[1].split(/\r?\n/)) {
    const idx = line.indexOf(":");
    if (idx === -1) continue;
    const key = line.slice(0, idx).trim();
    const val = line.slice(idx + 1).trim().replace(/^["']|["']$/g, "");
    if (key) out[key] = val;
  }
  return out;
}

/** Files without frontmatter (pipelines, conventions): name from filename, description from `## Purpose`. */
function headingMeta(text: string, file: string): { name: string; description: string } {
  const name = basename(file, ".md");
  let description = "";
  const idx = text.indexOf("## Purpose");
  if (idx !== -1) {
    const after = text.slice(idx + "## Purpose".length);
    description = after.split("\n").map((l) => l.trim()).find((l) => l.length > 0) ?? "";
  }
  return { name, description };
}

/** First paragraph of a README, used as a bundle's description. */
function readmeSummary(dir: string): string {
  const file = join(dir, "README.md");
  if (!existsSync(file)) return "";
  const lines = readFileSync(file, "utf8").split("\n");
  let i = 0;
  while (i < lines.length && (lines[i].trim() === "" || lines[i].startsWith("#"))) i++;
  const para: string[] = [];
  while (i < lines.length && lines[i].trim() !== "") {
    para.push(lines[i].trim());
    i++;
  }
  return para.join(" ");
}

/** Scan one capability-type directory inside a base (collection root or a bundle). */
function scanTypeDir(base: string, type: CapType, bundle?: string): Capability[] {
  const caps: Capability[] = [];
  if (type === "skill") {
    const dir = join(base, "skills");
    if (!existsSync(dir)) return caps;
    for (const entry of readdirSync(dir, { withFileTypes: true })) {
      if (!entry.isDirectory()) continue;
      const skillDir = join(dir, entry.name);
      const file = join(skillDir, "SKILL.md");
      if (!existsSync(file)) continue;
      const fm = parseFrontmatter(readFileSync(file, "utf8"));
      caps.push({
        type: "skill",
        name: fm.name ?? entry.name,
        description: fm.description ?? "",
        sourcePath: file,
        sourceCopyPath: skillDir,
        isDir: true,
        bundle,
      });
    }
    return caps;
  }

  const sub = type === "agent" ? "agents" : type === "pipeline" ? "pipelines" : "conventions";
  const dir = join(base, sub);
  if (!existsSync(dir)) return caps;
  for (const f of readdirSync(dir)) {
    if (!f.endsWith(".md")) continue;
    const file = join(dir, f);
    const text = readFileSync(file, "utf8");
    const fm = parseFrontmatter(text);
    const fallback = type === "agent" ? { name: basename(f, ".md"), description: "" } : headingMeta(text, f);
    caps.push({
      type,
      name: fm.name ?? fallback.name,
      description: fm.description ?? fallback.description,
      sourcePath: file,
      sourceCopyPath: file,
      isDir: false,
      bundle,
    });
  }
  return caps;
}

/** Folder names that hold capabilities; any other folder of a bundle is an extra. */
const CAPABILITY_DIRS = new Set(["skills", "agents", "pipelines", "conventions"]);
const ALL_TYPES: CapType[] = ["skill", "agent", "pipeline", "convention"];
/** What stays in a bundle's folder. Skills and agents have one source, the shared pool. */
const BUNDLE_TYPES: CapType[] = ["pipeline", "convention"];

function scanFlat(kitRoot?: string): Capability[] {
  return ALL_TYPES.flatMap((t) => scanTypeDir(collectionDir(kitRoot), t));
}

/**
 * The pool items a bundle installs. bundle.json (`{"includes": [...]}`) names them, so each has one source,
 * can be in several bundles and stays installable alone.
 */
function includedItems(dir: string, bundle: string, own: Capability[], flat: Capability[]): Capability[] {
  const file = join(dir, "bundle.json");
  if (!existsSync(file)) return [];
  const fail = (reason: string) => new Error(`bundle "${bundle}": ${reason}`);
  const text = readFileSync(file, "utf8");
  let includes: unknown;
  try {
    includes = JSON.parse(text)?.includes;
  } catch {
    throw fail("bundle.json is not valid JSON");
  }
  if (!Array.isArray(includes) || !includes.every((name) => typeof name === "string")) {
    throw fail('bundle.json needs an "includes" list of names');
  }
  return includes.map((name, index) => {
    if (includes.indexOf(name) !== index) throw fail(`includes "${name}" twice`);
    const matches = flat.filter((c) => c.name === name);
    if (own.some((c) => c.name === name && (matches.length === 0 || c.type === matches[0].type))) {
      throw fail(`includes "${name}", which it already contains`);
    }
    if (matches.length !== 1) throw fail(`includes "${name}", which is not one capability of the shared pool`);
    return matches[0];
  });
}

/** Bundles found under collection/bundles/, each a cohesive, independently adoptable unit. */
export function scanBundles(kitRoot?: string): Bundle[] {
  const root = bundlesDir(kitRoot);
  if (!existsSync(root)) return [];
  const flat = scanFlat(kitRoot);
  const bundles: Bundle[] = [];
  for (const entry of readdirSync(root, { withFileTypes: true })) {
    if (!entry.isDirectory()) continue;
    const dir = join(root, entry.name);
    for (const folder of ["skills", "agents"]) {
      if (existsSync(join(dir, folder))) {
        throw new Error(`bundle "${entry.name}" has a folder ${folder}/; move it to collection/${folder}/ and name the items in bundle.json`);
      }
    }
    const own = BUNDLE_TYPES.flatMap((t) => scanTypeDir(dir, t, entry.name));
    const recommends = join(dir, "RECOMMENDS.md");
    bundles.push({
      name: entry.name,
      description: readmeSummary(dir),
      dir,
      recommendsPath: existsSync(recommends) ? recommends : undefined,
      items: [...own, ...includedItems(dir, entry.name, own, flat)],
      extras: readdirSync(dir, { withFileTypes: true })
        .filter((e) => e.isDirectory() && !CAPABILITY_DIRS.has(e.name))
        .map((e) => e.name),
    });
  }
  return bundles;
}

/** Every capability once: flat collection items plus each bundle's own items. */
export function scanCatalog(kitRoot?: string): Capability[] {
  const bundled = scanBundles(kitRoot).flatMap((b) => b.items.filter((c) => c.bundle === b.name));
  return [...scanFlat(kitRoot), ...bundled];
}

export function findCapability(name: string, kitRoot?: string): { match?: Capability; ambiguous: Capability[] } {
  const matches = scanCatalog(kitRoot).filter((c) => c.name === name);
  if (matches.length === 1) return { match: matches[0], ambiguous: [] };
  return { ambiguous: matches.length > 1 ? matches : [] };
}

export function findBundle(name: string, kitRoot?: string): Bundle | undefined {
  return scanBundles(kitRoot).find((b) => b.name === name);
}

/** The bundles that install this capability. */
export function bundlesWith(cap: Capability, bundles: Bundle[]): Bundle[] {
  return bundles.filter((b) => b.items.some((i) => i.type === cap.type && i.name === cap.name));
}

/**
 * For a capability installed alone: the files it names that only its bundles ship, such as the convention and the
 * templates that an sdd skill reads. Undefined when nothing is missing.
 */
export function missingAlone(cap: Capability, bundles: Bundle[]): string | undefined {
  const text = readFileSync(cap.sourcePath, "utf8");
  const parts = bundlesWith(cap, bundles).flatMap((b) => {
    const own = b.items.filter((i) => i.bundle && i.name !== cap.name).map((i) => ({ name: i.name, label: `${i.type} ${i.name}` }));
    const named = [...own, ...b.extras.map((name) => ({ name, label: name }))].filter(({ name }) => new RegExp(`(?<![\\w-])${name}(?![\\w-])`).test(text));
    if (named.length === 0) return [];
    return `it also needs ${named.map((n) => n.label).join(", ")} of bundle "${b.name}"; "agentkit adopt ${b.name}" installs them`;
  });
  return parts.length > 0 ? `"${cap.name}" is installed alone: ${parts.join("; ")}.` : undefined;
}
