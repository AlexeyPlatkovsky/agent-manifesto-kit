import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, unlinkSync, writeFileSync } from "node:fs";
import { createInterface } from "node:readline/promises";
import { spawn } from "node:child_process";
import { tmpdir } from "node:os";
import { dirname, join, relative } from "node:path";
import { findBundle, findCapability, missingAlone, scanBundles, type Bundle, type Capability } from "../catalog.js";
import { bundleExtrasDestination, destinationFor, wiringHint, type Provider } from "../providers.js";
import { lint, transform } from "../portability.js";
import { describeRename, readRenames } from "../renames.js";
import { isInstalled, renderFile } from "../render.js";

// ── Supported CLIs ──────────────────────────────────────────────────────────

export type SupportedCli = "claude" | "codex" | "agy" | "aider" | "opencode" | "grok" | "kilo" | "qwen";

export const SUPPORTED_CLIS: readonly SupportedCli[] = [
  "claude", "codex", "agy", "aider", "opencode", "grok", "kilo", "qwen",
];

export function isSupportedCli(value: string): value is SupportedCli {
  return SUPPORTED_CLIS.includes(value as SupportedCli);
}

// ── CLI invocation strategies ───────────────────────────────────────────────
//
// direct — bin + args array, no shell. Safe for native binaries.
// stdin  — bin + args via shell (.cmd wrappers on Windows need shell:true).
//          Prompt is piped to stdin so multi-line content never enters args.
// bash   — bash -c '<cmd>' <promptFile> where $0 = promptFile.
//          $(cat "$0") expands to the full prompt without any quoting issues.

type CliInvocation =
  | { kind: "direct"; args: (prompt: string) => string[] }
  | { kind: "stdin";  bin: string; args: string[] }
  | { kind: "bash";   cmd: string };

export const CLI_INVOCATIONS: Record<SupportedCli, CliInvocation> = {
  // Piped via stdin (not argv) so large prompts never hit OS ARG_MAX limits.
  claude: { kind: "stdin", bin: "claude", args: ["--dangerously-skip-permissions", "-p"] },
  // workspace-write + never-approval: this handoff already runs in a project
  // the user chose to adapt, so Codex must not fall back to a read-only
  // sandbox or stop to ask for approval mid-run.
  codex: {
    kind: "stdin",
    bin: "codex",
    args: ["exec", "--skip-git-repo-check", "--sandbox", "workspace-write", "--ask-for-approval", "never", "-"],
  },
  agy:      { kind: "bash",   cmd: 'agy --dangerously-skip-permissions -p "$(cat "$0")"' },
  aider:    { kind: "bash",   cmd: 'aider --message "$(cat "$0")" --yes-always' },
  opencode: { kind: "bash",   cmd: 'opencode run "$(cat "$0")"' },
  grok:     { kind: "bash",   cmd: 'grok -p "$(cat "$0")"' },
  kilo:     { kind: "bash",   cmd: 'kilocode --auto "$(cat "$0")"' },
  qwen:     { kind: "bash",   cmd: 'qwen --prompt "$(cat "$0")"' },
};

export function buildPrompt(files: string[]): string {
  return `You have been asked, with the user's explicit approval, to adapt the
following AI capability files that were just adopted into this project:
${files.join("\n")}

This is an approved, actionable task, not a proposal or a discussion point.
Do not ask for confirmation, do not stop to summarize a plan, and do not
treat this message as background context — edit the files directly now.

Before editing anything:
1. Read CLAUDE.md (or AGENTS.md if present), README.md, and any project
   specification files under .docs/ or .ai/docs/.
2. Build a clear picture of the project's domain, naming conventions,
   file structure, tools in use, and vocabulary.

Adapt each file to this project:
- Replace generic references with project-specific names, paths, and terms
- Align tool references and file paths to what this project actually uses
- Preserve the file's structure, scope, and intent exactly
- Leave files that need no changes untouched

Apply the edits yourself, in this working directory, as your final action —
do not defer them to the user.`;
}

const SPINNER = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"];

// On Windows, `bash` in PATH resolves to the WSL relay (C:\Windows\System32\bash.exe),
// which fails when WSL has no distro or no /bin/bash. Prefer Git Bash explicitly.
function findBash(): string {
  if (process.platform !== "win32") return "bash";
  const candidates = [
    `${process.env.LOCALAPPDATA}\\Programs\\Git\\bin\\bash.exe`,
    `${process.env.PROGRAMFILES}\\Git\\bin\\bash.exe`,
    `${process.env["PROGRAMFILES(X86)"]}\\Git\\bin\\bash.exe`,
    "C:\\Program Files\\Git\\bin\\bash.exe",
  ];
  for (const c of candidates) {
    try { if (existsSync(c)) return c; } catch { /* skip */ }
  }
  return "bash";
}

export async function invokeAi(inv: CliInvocation, prompt: string, cwd: string, cli: string): Promise<number> {
  console.log(`\nRunning ${cli} to adapt adopted files — this may take a several minutes…`);

  let promptFile: string | undefined;
  let child: ReturnType<typeof spawn>;

  if (inv.kind === "direct") {
    const [bin, ...args] = inv.args(prompt);
    child = spawn(bin, args, { stdio: "inherit", cwd });
  } else if (inv.kind === "stdin") {
    child = spawn(inv.bin, inv.args, {
      stdio: ["pipe", "inherit", "inherit"],
      cwd,
      shell: process.platform === "win32",
    });
    child.stdin!.write(prompt, "utf8");
    child.stdin!.end();
  } else {
    promptFile = join(tmpdir(), `akt-prompt-${Date.now()}.txt`);
    writeFileSync(promptFile, prompt, "utf8");
    child = spawn(findBash(), ["-c", inv.cmd, promptFile], { stdio: "inherit", cwd });
  }

  // Spinner on stderr — visible when the AI CLI is silent during thinking.
  let frame = 0;
  const start = Date.now();
  const timer = setInterval(() => {
    const s = Math.floor((Date.now() - start) / 1000);
    const ts = `${Math.floor(s / 60)}:${(s % 60).toString().padStart(2, "0")}`;
    process.stderr.write(`\r${SPINNER[frame++ % SPINNER.length]} Working… ${ts}  `);
  }, 200);

  return new Promise((resolve) => {
    const cleanup = () => {
      clearInterval(timer);
      process.stderr.write("\r\x1b[K");
      if (promptFile) { try { unlinkSync(promptFile); } catch { /* ignore */ } }
    };
    child.on("error", (err) => {
      cleanup();
      console.error(`Failed to launch ${cli}: ${err instanceof Error ? err.message : String(err)}`);
      resolve(1);
    });
    child.on("close", (code) => {
      cleanup();
      resolve(code ?? 1);
    });
  });
}

// ── Conflict prompt ─────────────────────────────────────────────────────────

type ConflictChoice = "replace" | "replace-all" | "skip" | "skip-all";

async function promptConflict(target: string): Promise<ConflictChoice> {
  const rl = createInterface({ input: process.stdin, output: process.stdout });
  // Without this, a closed stdin ends the process silently with exit code 0.
  const closed = new Promise<never>((_, reject) => rl.once("close", () => reject(new Error(
    `${target} exists and no answer was given; nothing was replaced. Use --force to replace existing targets.`))));
  closed.catch(() => {});
  try {
    for (;;) {
      const ans = (await Promise.race([closed, rl.question(
        `Target already exists: ${target}\n[r] replace  [s] skip  [A] replace all  [S] skip all: `,
      )])).trim();
      if (ans === "r") return "replace";
      if (ans === "s") return "skip";
      if (ans === "A") return "replace-all";
      if (ans === "S") return "skip-all";
      console.log("Please enter r, s, A, or S.");
    }
  } finally {
    rl.close();
  }
}

// ── Adopt implementation ────────────────────────────────────────────────────

export interface AdoptOptions {
  name: string;
  provider: Provider;
  projectRoot: string;
  force?: boolean;
  cli?: SupportedCli;
}

function walkMd(dir: string): string[] {
  const out: string[] = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const p = join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walkMd(p));
    else if (entry.name.endsWith(".md")) out.push(p);
  }
  return out;
}

// Dotfiles (.gitkeep, .DS_Store, ...) are housekeeping, not adaptation-worthy content.
function walkAll(dir: string): string[] {
  const out: string[] = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (entry.name.startsWith(".")) continue;
    const p = join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walkAll(p));
    else out.push(p);
  }
  return out;
}

function surfaceCompanions(recommendsPath: string): void {
  const rows = readFileSync(recommendsPath, "utf8")
    .split("\n")
    .map((l) => /^\|\s*`([^`]+)`\s*\|\s*([^|]+)\|\s*([^|]*)\|/.exec(l))
    .filter((m): m is RegExpExecArray => m !== null)
    // A companion from elsewhere is named with its address; agentkit cannot install it.
    .map((m) => `  - ${m[1]} (${m[2].trim()}${m[3].startsWith("https://") ? `, not from this kit: ${m[3].trim()}` : ""})`);
  if (rows.length === 0) return;
  console.log("\nRecommended companions (optional, not installed):");
  for (const r of rows) console.log(r);
  console.log("Adopt any you want with: agentkit adopt <name>");
}

async function adoptBundle(bundle: Bundle, opts: AdoptOptions, onFile?: (path: string) => void): Promise<number> {
  let bulkAction: "replace" | "skip" | null = null;
  const toProcess: Array<{ item: Capability; target: string }> = [];
  const current: Capability[] = [];

  for (const item of bundle.items) {
    const target = destinationFor(item, opts.provider, opts.projectRoot);
    if (!existsSync(target)) {
      toProcess.push({ item, target });
      continue;
    }
    // Another bundle may have installed the same pool item already.
    if (isInstalled(item, opts.provider, opts.projectRoot)) {
      current.push(item);
      continue;
    }
    const choice = opts.force ? "replace" : bulkAction ?? await promptConflict(target);
    if (choice === "replace-all") bulkAction = "replace";
    if (choice === "skip-all") bulkAction = "skip";
    if (choice === "replace" || choice === "replace-all") toProcess.push({ item, target });
  }

  // Nothing is deleted before every question has its answer.
  for (const { item, target } of toProcess) {
    rmSync(target, { recursive: true, force: true });
    mkdirSync(dirname(target), { recursive: true });
    if (item.isDir) {
      cpSync(item.sourceCopyPath, target, { recursive: true });
      for (const md of walkMd(target)) {
        const content = readFileSync(md, "utf8");
        for (const f of lint(content)) {
          console.warn(`warning: ${relative(target, md)}:${f.line} contains "${f.token}" — review for ${opts.provider}.`);
        }
        writeFileSync(md, transform(content, opts.provider));
        onFile?.(md);
      }
    } else {
      const content = readFileSync(item.sourceCopyPath, "utf8");
      for (const f of lint(content)) {
        console.warn(`warning: ${item.name}:${f.line} contains "${f.token}" — review for ${opts.provider}.`);
      }
      writeFileSync(target, renderFile(item, content, opts.provider));
      onFile?.(target);
    }
  }

  const extrasBase = bundleExtrasDestination(bundle.name, opts.provider, opts.projectRoot);
  for (const name of bundle.extras) {
    const src = join(bundle.dir, name);
    const dest = join(extrasBase, name);
    mkdirSync(dirname(dest), { recursive: true });
    cpSync(src, dest, { recursive: true });
    for (const f of walkAll(dest)) onFile?.(f);
  }

  console.log(`Adopted bundle "${bundle.name}" (${opts.provider}) -> ${opts.projectRoot}`);
  for (const { item } of toProcess) console.log(`  + ${item.type} ${item.name}`);
  for (const item of current) console.log(`  = ${item.type} ${item.name} (already installed)`);
  console.log(wiringHint(opts.provider));
  if (bundle.recommendsPath) surfaceCompanions(bundle.recommendsPath);
  return 0;
}

async function adoptSingle(match: Capability, opts: AdoptOptions, onFile?: (path: string) => void): Promise<number> {
  const target = destinationFor(match, opts.provider, opts.projectRoot);
  if (!opts.force && existsSync(target) && isInstalled(match, opts.provider, opts.projectRoot)) {
    console.log(`${match.type} "${match.name}" is already installed and current -> ${target}`);
    onFile?.(match.isDir ? join(target, "SKILL.md") : target);
    return 0;
  }
  if (existsSync(target)) {
    if (opts.force) {
      rmSync(target, { recursive: true, force: true });
    } else {
      const choice = await promptConflict(target);
      if (choice === "skip" || choice === "skip-all") {
        console.log(`Skipped ${match.name}.`);
        return 0;
      }
      rmSync(target, { recursive: true, force: true });
    }
  }

  for (const f of lint(readFileSync(match.sourcePath, "utf8"))) {
    console.warn(`warning: ${match.name}:${f.line} contains "${f.token}" — review before relying on it for ${opts.provider}.`);
  }

  mkdirSync(dirname(target), { recursive: true });
  if (match.isDir) {
    cpSync(match.sourceCopyPath, target, { recursive: true });
    for (const md of walkMd(target)) {
      writeFileSync(md, transform(readFileSync(md, "utf8"), opts.provider));
      onFile?.(md);
    }
  } else {
    writeFileSync(target, renderFile(match, readFileSync(match.sourceCopyPath, "utf8"), opts.provider));
    onFile?.(target);
  }

  console.log(`Adopted ${match.type} "${match.name}" (${opts.provider}) -> ${target}`);
  const missing = missingAlone(match, scanBundles());
  if (missing) console.log(`Note: ${missing}`);
  console.log(wiringHint(opts.provider));
  return 0;
}

export async function adopt(options: AdoptOptions, onFile?: (path: string) => void): Promise<number> {
  let opts = options;
  const rename = readRenames().get(opts.name);
  if (rename) {
    if (!rename.to) {
      console.error(`adopt: ${describeRename(rename)}.`);
      return 1;
    }
    console.warn(`renamed: ${describeRename(rename)}`);
    const former = destinationFor({ type: "skill", name: opts.name, isDir: true } as Capability, opts.provider, opts.projectRoot);
    if (existsSync(former)) console.warn(`note: the former copy stays at ${former}; move your changes and delete it.`);
    opts = { ...opts, name: rename.to };
  }
  const files: string[] = [];
  const track = (p: string) => { files.push(p); onFile?.(p); };

  const bundle = findBundle(opts.name);
  let code: number;

  if (bundle) {
    code = await adoptBundle(bundle, opts, track);
  } else {
    const { match, ambiguous } = findCapability(opts.name);
    if (ambiguous.length > 0) {
      console.error(`Ambiguous name "${opts.name}" matches: ${ambiguous.map((c) => `${c.type}/${c.name}`).join(", ")}.`);
      console.error("Names are expected to be unique; resolve the collision in the kit before adopting.");
      return 1;
    }
    if (!match) {
      console.error(`No capability named "${opts.name}". Run "agentkit list" to see options.`);
      return 1;
    }
    if (match.bundle) {
      console.error(`"${match.name}" is part of the "${match.bundle}" bundle and depends on other files in it.`);
      console.error(`Adopt the whole bundle instead: agentkit adopt ${match.bundle}`);
      return 1;
    }
    code = await adoptSingle(match, opts, track);
  }

  if (code !== 0 || !opts.cli) return code;
  if (files.length === 0) {
    console.log("No files adopted; nothing to adapt.");
    return 0;
  }

  try {
    return await invokeAi(CLI_INVOCATIONS[opts.cli], buildPrompt(files), opts.projectRoot, opts.cli);
  } catch (err) {
    console.error(`Failed to launch ${opts.cli}: ${err instanceof Error ? err.message : String(err)}`);
    return 1;
  }
}
