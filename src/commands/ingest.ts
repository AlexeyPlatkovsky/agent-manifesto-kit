import { cpSync, existsSync, mkdirSync, readFileSync, realpathSync, rmSync, statSync, writeFileSync } from "node:fs";
import { basename, join, relative, resolve } from "node:path";
import { findCapability, packageRoot } from "../catalog.js";
import { codexTomlAgentToMarkdown, parseMarkdown } from "../agent-format.js";
import { lint } from "../portability.js";
import { walkFiles } from "../render.js";

export interface IngestOptions {
  /** Skill folder (containing SKILL.md), Claude agent `.md`, or Codex agent `.toml`. */
  source: string;
  /** Bundle whose bundle.json list also gets the item. The item itself always goes to the shared pool. */
  bundle?: string;
  /** Kit checkout whose collection/ receives the item (default: this package). */
  kitRoot?: string;
  replace?: boolean;
}

type Kind = "skill" | "agent";

const NAME = /^[a-z0-9][a-z0-9-]*$/;

/** Codex-native locations mapped back to the canonical `.claude/` tokens that adopt/sync rewrite. */
export function toCanonicalPaths(content: string): string {
  return content
    .replace(/\.codex\/agents\/([A-Za-z0-9_.-]+)\.toml/g, ".claude/agents/$1.md")
    .split(".agents/skills/")
    .join(".claude/skills/");
}

/** Add a name to a bundle's list, creating the list for a new bundle. */
function addToBundle(dir: string, name: string): void {
  const file = join(dir, "bundle.json");
  const bundle = existsSync(file) ? JSON.parse(readFileSync(file, "utf8")) : { includes: [] };
  if (!Array.isArray(bundle.includes)) throw new Error(`${file} needs an "includes" list`);
  if (bundle.includes.includes(name)) return;
  bundle.includes.push(name);
  mkdirSync(dir, { recursive: true });
  writeFileSync(file, JSON.stringify(bundle, null, 2) + "\n");
}

function fail(message: string): number {
  console.error(`ingest: ${message}`);
  return 1;
}

export function ingest(opts: IngestOptions): number {
  const source = resolve(opts.source);
  if (!existsSync(source)) return fail(`source not found: ${opts.source}`);
  const kitRoot = resolve(opts.kitRoot ?? packageRoot());
  const collection = join(kitRoot, "collection");
  if (!existsSync(collection)) return fail(`no collection/ directory in kit root ${kitRoot}`);
  if (opts.bundle !== undefined && !NAME.test(opts.bundle)) return fail(`invalid bundle name "${opts.bundle}"`);

  let kind: Kind;
  let content: string;
  let skillDir: string | undefined;
  if (statSync(source).isDirectory()) {
    const skillFile = join(source, "SKILL.md");
    if (!existsSync(skillFile)) return fail(`${opts.source} is a directory without SKILL.md`);
    kind = "skill";
    skillDir = source;
    content = readFileSync(skillFile, "utf8");
  } else if (source.endsWith(".toml")) {
    kind = "agent";
    try {
      const converted = codexTomlAgentToMarkdown(readFileSync(source, "utf8"));
      for (const key of converted.skipped) console.warn(`warning: ${basename(source)}: "${key}" is not a scalar setting and was not ingested.`);
      content = converted.markdown;
    } catch (err) {
      return fail(`${opts.source}: ${err instanceof Error ? err.message : String(err)}`);
    }
  } else if (source.endsWith(".md")) {
    kind = "agent";
    content = readFileSync(source, "utf8");
  } else {
    return fail(`unsupported source ${opts.source}: expected a skill folder, an agent .md, or a Codex agent .toml`);
  }

  const { frontmatter } = parseMarkdown(content);
  const fmName = typeof frontmatter.name === "string" ? frontmatter.name : "";
  const fallback = kind === "skill" ? basename(source) : basename(source).replace(/\.(md|toml)$/, "");
  const name = fmName || fallback;
  if (!NAME.test(name)) return fail(`invalid capability name "${name}" (use lowercase letters, digits and hyphens)`);
  if (typeof frontmatter.description !== "string" || frontmatter.description.trim() === "") {
    return fail(`${name} has no frontmatter description; add one before ingesting`);
  }

  const target = kind === "skill" ? join(collection, "skills", name) : join(collection, "agents", `${name}.md`);

  // An item that is in the pool already only joins the bundle's list; copying it onto itself would delete it.
  if (existsSync(target) && realpathSync(source) === realpathSync(target)) {
    if (!opts.bundle) return fail(`${relative(kitRoot, target)} is the pool's own copy; nothing to ingest`);
    addToBundle(join(collection, "bundles", opts.bundle), name);
    console.log(`"${name}" is in the pool already; added to the list of bundle "${opts.bundle}"`);
    return 0;
  }

  const existing = findCapability(name, kitRoot);
  const clash = [...(existing.match ? [existing.match] : []), ...existing.ambiguous];
  const elsewhere = clash.filter((c) => resolve(c.sourceCopyPath) !== target);
  if (elsewhere.length > 0) {
    return fail(`"${name}" already exists at ${elsewhere.map((c) => relative(kitRoot, c.sourceCopyPath)).join(", ")}; capability names must be unique`);
  }
  if (existsSync(target)) {
    if (!opts.replace) return fail(`${relative(kitRoot, target)} already exists; pass --replace to overwrite it`);
    rmSync(target, { recursive: true, force: true });
  }

  const written: string[] = [];
  if (skillDir) {
    for (const file of walkFiles(skillDir)) {
      const dest = join(target, relative(skillDir, file));
      mkdirSync(join(dest, ".."), { recursive: true });
      if (file.endsWith(".md")) writeFileSync(dest, toCanonicalPaths(readFileSync(file, "utf8")));
      else cpSync(file, dest);
      written.push(dest);
    }
  } else {
    mkdirSync(join(target, ".."), { recursive: true });
    writeFileSync(target, toCanonicalPaths(content));
    written.push(target);
  }

  for (const file of written.filter((f) => f.endsWith(".md"))) {
    for (const f of lint(readFileSync(file, "utf8"))) {
      console.warn(`warning: ${relative(kitRoot, file)}:${f.line} contains "${f.token}" — make it provider-neutral.`);
    }
  }
  console.log(`Ingested ${kind} "${name}" -> ${relative(kitRoot, target)} (${written.length} file(s))`);
  if (!opts.bundle) return 0;
  const bundleDir = join(collection, "bundles", opts.bundle);
  addToBundle(bundleDir, name);
  console.log(`Added to the list of bundle "${opts.bundle}"`);
  if (!existsSync(join(bundleDir, "README.md"))) {
    console.log(`Note: bundle "${opts.bundle}" has no README.md yet; its first paragraph becomes the bundle description.`);
  }
  return 0;
}
