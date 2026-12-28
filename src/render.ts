import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join, relative } from "node:path";
import type { Capability } from "./catalog.js";
import { destinationFor, type Provider } from "./providers.js";
import { renderAgent, transform } from "./portability.js";

/** Files of a capability folder, without dotfiles and Python bytecode. */
export function walkFiles(dir: string): string[] {
  const out: string[] = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (entry.name.startsWith(".") || entry.name === "__pycache__") continue;
    const p = join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walkFiles(p));
    else out.push(p);
  }
  return out;
}

/** Render a single-file capability in the provider's native format, reporting dropped metadata. */
export function renderFile(cap: Capability, content: string, provider: Provider): string {
  if (cap.type !== "agent") return transform(content, provider);
  const { content: rendered, dropped } = renderAgent(content, provider, cap.name);
  if (dropped.length > 0) {
    console.warn(`warning: ${cap.name}: frontmatter ${dropped.join(", ")} has no ${provider} equivalent and was not carried over.`);
  }
  return rendered;
}

/** Every file a capability installs for a provider: absolute target path -> content. */
export function renderCapability(cap: Capability, provider: Provider, projectRoot: string): Map<string, Buffer> {
  const target = destinationFor(cap, provider, projectRoot);
  if (!cap.isDir) return new Map([[target, Buffer.from(renderFile(cap, readFileSync(cap.sourceCopyPath, "utf8"), provider))]]);
  return new Map(walkFiles(cap.sourceCopyPath).map((file) => [
    join(target, relative(cap.sourceCopyPath, file)),
    file.endsWith(".md") ? Buffer.from(transform(readFileSync(file, "utf8"), provider)) : readFileSync(file),
  ]));
}

/** True when the installed copy already equals what the kit would write. */
export function isInstalled(cap: Capability, provider: Provider, projectRoot: string): boolean {
  return [...renderCapability(cap, provider, projectRoot)].every(([path, content]) => existsSync(path) && readFileSync(path).equals(content));
}
