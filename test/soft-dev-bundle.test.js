import { test } from "node:test";
import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import { chmodSync, existsSync, linkSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, symlinkSync, unlinkSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { delimiter, dirname, join } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";
import { sync } from "../dist/commands/sync.js";
import { planActivation } from "../collection/bundles/soft-dev/skills/soft-dev-setup/scripts/setup.mjs";

const BUNDLE = fileURLToPath(new URL("../collection/bundles/soft-dev/", import.meta.url));
const SETUP = join(BUNDLE, "skills/soft-dev-setup/scripts/setup.mjs");
const DELEGATE = join(BUNDLE, "skills/soft-delegation/scripts/delegate.py");
const BOTH = ["codex", "claude"];

function tempDir(t) {
  const dir = mkdtempSync(join(tmpdir(), "akt-soft-dev-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  return dir;
}

// --- planActivation ---

/** Apply a plan to the inputs, the way setup.mjs does with files. */
function step(state, options) {
  const plan = planActivation({ ...state, ...options });
  return {
    agents: "AGENTS.md" in plan ? plan["AGENTS.md"] : state.agents,
    claude: "CLAUDE.md" in plan ? plan["CLAUDE.md"] : state.claude,
  };
}
const on = (state, providers = BOTH) => step(state, { providers, remove: false });
const off = (state) => step(state, { providers: [], remove: true });

test("activation round trip restores every kind of original", () => {
  for (const original of [null, "", "x", "x\n", "x\r\ny", "x\r\n", "\uFEFFx\n\n", "a\nb\r\n", " \n"]) {
    const state = { agents: original, claude: original };
    const active = on(state);
    for (const text of Object.values(active)) {
      assert.ok(text.startsWith(original ?? ""));
      assert.match(text, /soft-delegation\/SKILL\.md/);
    }
    assert.deepEqual(planActivation({ ...active, providers: BOTH, remove: false }), {}, "second run changes nothing");
    assert.deepEqual(off(active), state, JSON.stringify(original));
  }
  assert.deepEqual(planActivation({ agents: "x", claude: null, providers: [], remove: true }), {});
});

test("the section uses the file's line ending and survives a line ending conversion", () => {
  const { agents } = on({ agents: "x\r\n", claude: null }, ["codex"]);
  assert.doesNotMatch(agents, /[^\r]\n/);
  const converted = agents.replace(/\r\n/g, "\n");
  assert.deepEqual(planActivation({ agents: converted, claude: null, providers: ["codex"], remove: false }), {});
  assert.equal(off({ agents: converted, claude: null }).agents, "x\n");
});

test("removal keeps text that the user added around the section", () => {
  const created = on({ agents: null, claude: null }).agents;
  assert.equal(off({ agents: `${created}mine`, claude: null }).agents, "mine");
  assert.equal(off({ agents: `mine\n${created}`, claude: null }).agents, "mine\n");
  const appended = on({ agents: "no newline", claude: null }, ["codex"]).agents;
  assert.equal(off({ agents: `${appended}after\n`, claude: null }).agents, "no newline\nafter\n");
});

test("each provider gets its own path, and changing the selection moves the section", () => {
  const start = { agents: "a\n", claude: "c\n" };
  const both = on(start);
  assert.match(both.agents, /\.agents\/skills\/soft-delegation/);
  assert.doesNotMatch(both.agents, /\.claude\/skills/);
  assert.match(both.claude, /\.claude\/skills\/soft-delegation/);
  const codexOnly = on(both, ["codex"]);
  assert.equal(codexOnly.agents, both.agents);
  assert.equal(codexOnly.claude, "c\n");
  assert.deepEqual(on(codexOnly, ["claude"]), { agents: "a\n", claude: both.claude });
});

test("a live @AGENTS.md import gives one shared section", () => {
  const shared = on({ agents: "a\n", claude: "# C\n@AGENTS.md\n" });
  assert.equal(shared.claude, "# C\n@AGENTS.md\n");
  assert.match(shared.agents, /\.agents\/skills\/soft-delegation.*\.claude\/skills\/soft-delegation/);
  // An import added after activation drops the duplicate.
  const before = on({ agents: "a\n", claude: "c\n" });
  assert.equal(on({ ...before, claude: `@AGENTS.md\n${before.claude}` }).claude, "@AGENTS.md\nc\n");
  // Claude alone still needs its own section.
  assert.match(on({ agents: "a\n", claude: "@AGENTS.md\n" }, ["claude"]).claude, /soft-delegation/);
  for (const text of ["`@AGENTS.md`", "```\n@AGENTS.md\n```\n", "<!-- @AGENTS.md -->", "me@AGENTS.md", "@AGENTS.md.bak"]) {
    assert.match(on({ agents: "a\n", claude: text }).claude, /soft-delegation/, text);
  }
});

test("each section names its lead agents and excludes the others", () => {
  for (const claude of ["c\n", "@AGENTS.md\n"]) {
    const codexOnly = on({ agents: "a\n", claude }, ["codex"]);
    assert.equal(codexOnly.claude, claude);
    assert.match(codexOnly.agents, /only when the lead agent is Codex\. This section gives NO permission to\nClaude Code and any other agent, even when they read it through an import/);
    const claudeOnly = on({ agents: "a\n", claude }, ["claude"]);
    assert.equal(claudeOnly.agents, "a\n");
    assert.match(claudeOnly.claude, /only when the lead agent is Claude Code\. This section gives NO permission to\nCodex and any other agent/);
  }
  const separate = on({ agents: "a\n", claude: "c\n" });
  assert.match(separate.agents, /NO permission to\nClaude Code/);
  assert.match(separate.claude, /NO permission to\nCodex/);
  const shared = on({ agents: "a\n", claude: "@AGENTS.md\n" }).agents;
  assert.match(shared, /lead agent is Codex or Claude Code\. This section gives NO permission to\nany other agent/);
  for (const text of [separate.agents, separate.claude, shared]) {
    assert.match(text, /launcher sends the approved task and the relevant project content to Anthropic and uses\nthe user's Claude quota/);
  }
});

test("damaged or edited sections are refused, also on removal", () => {
  const { agents } = on({ agents: "a\n", claude: null }, ["codex"]);
  const damaged = [
    agents.replace("Keep decisions", "Keep no"),
    agents.replace("origin=existing", "origin=created"),
    agents.replace(/<!-- agentkit:soft-dev end -->/, ""),
    agents.replace(/<!-- agentkit:soft-dev begin[^>]*-->/, ""),
    agents + agents,
  ];
  for (const text of damaged) {
    for (const remove of [false, true]) {
      assert.throws(() => planActivation({ agents: text, claude: null, providers: ["codex"], remove }), /AGENTS\.md/);
      assert.throws(() => planActivation({ agents: text, claude: null, providers: ["claude"], remove }), /AGENTS\.md/);
    }
  }
});

test("planActivation rejects an unusable provider list", () => {
  assert.throws(() => planActivation({ agents: null, claude: null, providers: ["other"], remove: false }), /unknown provider/);
  assert.throws(() => planActivation({ agents: null, claude: null, providers: [], remove: false }), /at least one/);
});

// --- setup.mjs as a command ---

function project(t, providers = BOTH) {
  const dir = tempDir(t);
  for (const root of providers.map((p) => (p === "codex" ? ".agents" : ".claude"))) {
    const skill = join(dir, root, "skills/soft-delegation");
    mkdirSync(join(skill, "scripts"), { recursive: true });
    writeFileSync(join(skill, "SKILL.md"), "");
    writeFileSync(join(skill, "scripts/delegate.py"), "");
  }
  const setup = (...args) => spawnSync(process.execPath, [SETUP, ...args], { cwd: dir, encoding: "utf8" });
  return { dir, setup };
}

test("setup previews, creates, and deletes only what it created", (t) => {
  const { dir, setup } = project(t);
  writeFileSync(join(dir, "CLAUDE.md"), "");
  chmodSync(join(dir, "CLAUDE.md"), 0o600);
  const preview = setup();
  assert.equal(preview.status, 0, preview.stderr);
  assert.match(preview.stdout, /create AGENTS\.md[\s\S]*permits in advance[\s\S]*update CLAUDE\.md/);
  assert.ok(!existsSync(join(dir, "AGENTS.md")));
  assert.equal(setup("--apply").status, 0);
  if (process.platform !== "win32") assert.equal(statSync(join(dir, "CLAUDE.md")).mode & 0o777, 0o600);
  assert.match(setup("--apply").stdout, /Nothing to change/);
  assert.equal(setup("--remove").status, 0);
  assert.ok(existsSync(join(dir, "AGENTS.md")), "removal without --apply is a preview");
  assert.equal(setup("--remove", "--apply").status, 0);
  assert.deepEqual(readdirSync(dir).sort(), [".agents", ".claude", "CLAUDE.md"], "no temporary files stay");
  assert.equal(readFileSync(join(dir, "CLAUDE.md"), "utf8"), "");
});

test("setup writes nothing when either file or an argument is unacceptable", (t) => {
  const cases = {
    symlink: (dir) => { writeFileSync(join(dir, "real"), "r"); symlinkSync("real", join(dir, "CLAUDE.md")); },
    "dangling symlink": (dir) => symlinkSync("missing", join(dir, "CLAUDE.md")),
    "hard link": (dir) => { writeFileSync(join(dir, "real"), "r"); linkSync(join(dir, "real"), join(dir, "CLAUDE.md")); },
    directory: (dir) => mkdirSync(join(dir, "CLAUDE.md")),
    "invalid UTF-8": (dir) => writeFileSync(join(dir, "CLAUDE.md"), Buffer.from([0xff, 0x41])),
    "edited section": (dir) => writeFileSync(join(dir, "CLAUDE.md"), "<!-- agentkit:soft-dev begin -->"),
  };
  for (const [name, prepare] of Object.entries(cases)) {
    const { dir, setup } = project(t);
    writeFileSync(join(dir, "AGENTS.md"), "keep");
    prepare(dir);
    for (const args of [["--apply"], ["--apply", "--provider", "codex"], ["--remove", "--apply"]]) {
      const result = setup(...args);
      assert.equal(result.status, 1, `${name} ${args}`);
      assert.match(result.stderr, /CLAUDE\.md/, name);
      assert.equal(readFileSync(join(dir, "AGENTS.md"), "utf8"), "keep", name);
    }
  }
  const { dir, setup } = project(t);
  for (const args of [["--bogus"], ["--provider", "other"], ["--remove", "--provider", "codex"]]) {
    assert.equal(setup(...args, "--apply").status, 1, args.join(" "));
  }
  assert.ok(!existsSync(join(dir, "AGENTS.md")));
});

test("setup requires the skill of each selected provider", (t) => {
  const { dir, setup } = project(t, ["codex"]);
  assert.match(setup("--apply").stderr, /\.claude\/skills\/soft-delegation\/SKILL\.md is missing/);
  assert.ok(!existsSync(join(dir, "AGENTS.md")));
  assert.equal(setup("--apply", "--provider", "codex").status, 0);
  assert.ok(!existsSync(join(dir, "CLAUDE.md")));
});

test("synced agents are read-only for both providers", (t) => {
  const dir = tempDir(t);
  assert.equal(sync({ projectRoot: dir, names: ["soft-dev"] }), 0);
  for (const name of ["soft-dev-worker", "soft-dev-reviewer"]) {
    assert.match(readFileSync(join(dir, `.claude/agents/${name}.md`), "utf8"), /^tools: Read, Glob, Grep$/m);
    assert.match(readFileSync(join(dir, `.codex/agents/${name}.toml`), "utf8"), /^sandbox_mode = "read-only"$/m);
  }
  const skill = readFileSync(join(dir, ".agents/skills/soft-delegation/references/launcher.md"), "utf8");
  assert.doesNotMatch(skill, /\.codex\/settings/);
  assert.match(skill, /Claude Code settings folder/);
  assert.match(skill, /python3 -I \.agents\/skills\/soft-delegation\/scripts\/delegate\.py/);
});

test("the helpers name a smaller model for both providers, the reviewer keeps the session's", (t) => {
  const dir = tempDir(t);
  const warnings = [];
  const warn = console.warn;
  console.warn = (...args) => warnings.push(args.join(" "));
  try { assert.equal(sync({ projectRoot: dir, names: ["soft-dev"] }), 0); } finally { console.warn = warn; }
  assert.ok(!warnings.some((line) => /soft-dev-(executor|worker): frontmatter .*\b(model|effort)\b/.test(line)), warnings.join("\n"));
  const read = (file) => readFileSync(join(dir, file), "utf8");
  for (const [name, effort] of [["soft-dev-executor", "medium"], ["soft-dev-worker", "high"]]) {
    assert.match(read(`.claude/agents/${name}.md`), new RegExp(`^model: sonnet\neffort: ${effort}$`, "m"));
    const toml = read(`.codex/agents/${name}.toml`);
    assert.match(toml, /^model = "gpt-6\.2-sol"$/m);
    assert.match(toml, new RegExp(`^model_reasoning_effort = "${effort}"$`, "m"));
  }
  assert.match(read(".claude/agents/soft-dev-executor.md"), /^tools: .*\bEdit\b/m);
  assert.doesNotMatch(read(".codex/agents/soft-dev-executor.toml"), /^sandbox_mode/m);
  for (const file of [".claude/agents/soft-dev-reviewer.md", ".codex/agents/soft-dev-reviewer.toml"]) {
    assert.doesNotMatch(read(file), /^model/m, file);
  }
});

test("only the skill holds the threshold, and it names existing helpers", () => {
  const skill = readFileSync(join(BUNDLE, "skills/soft-delegation/SKILL.md"), "utf8");
  const { agents } = on({ agents: null, claude: null });
  assert.match(skill, /Under about 8 steps: do it here/);
  assert.match(agents, /Below the skill's threshold/);
  assert.doesNotMatch(agents, /\d+ (steps|calls|of your)/);
  for (const [, name] of skill.matchAll(/`(soft-dev-[a-z]+)`/g)) assert.ok(existsSync(join(BUNDLE, `agents/${name}.md`)), name);
});

test("launcher requirements are not part of the setup for subagents", () => {
  const install = readFileSync(join(BUNDLE, "README.md"), "utf8").split("## Install\n")[1].split("\n## ")[0];
  assert.doesNotMatch(/```bash\n([\s\S]*?)```/.exec(install)[1], /delegate\.py/);
  assert.match(install, /Only if you want to use the review launcher/);
});

// --- delegate.py with a fake claude; no account or network is used ---

const FAKE = `#!/usr/bin/env node
const fs = require("node:fs");
const path = require("node:path");
const log = process.env.FAKE_LOG;
const argv = process.argv.slice(2);
const probe = ["--version", "--help"].includes(argv[0]);
const stdin = probe ? "" : fs.readFileSync(0, "utf8");
const file = path.join(log, process.pid + (probe ? ".probe" : ".json"));
fs.writeFileSync(file + ".part", JSON.stringify({ argv, stdin, cwd: process.cwd(), env: process.env, pid: process.pid }));
fs.renameSync(file + ".part", file);
const mode = (/MODE:(\\w+)/.exec(stdin) || [])[1];
const answer = (extra) => console.log(JSON.stringify({ type: "result", subtype: "success", is_error: false, result: "fake answer", ...extra }));
if (argv[0] === "--version") console.log("9.9.9 (fake)");
else if (argv[0] === "--help") console.log("Options:\\n  --print  x\\n" + (process.env.FAKE_OLD ? "  --restricted-other  x" : "  --restricted  x"));
else if (mode === "hang") setInterval(() => {}, 1000);
else if (mode === "paidhang") { answer({ total_cost_usd: 0.25 }); setInterval(() => {}, 1000); }
else if (mode === "paiderror") { answer({ is_error: true, result: "broken", total_cost_usd: 0.5 }); process.exitCode = 1; }
else if (mode === "paidempty") answer({ result: "", total_cost_usd: 0.75 });
else if (mode === "badcost") answer({ total_cost_usd: "top-secret-value" });
else if (mode === "auth") { answer({ is_error: true, result: "Please run /login " + process.env.FAKE_TOKEN }); console.error(process.env.FAKE_TOKEN); process.exitCode = 1; }
else if (mode === "error") answer({ is_error: true, result: "broken" });
else if (mode === "subtype") answer({ subtype: "error_during_execution" });
else if (mode === "exit") { answer(); process.exitCode = 3; }
else if (mode === "invalid") console.log("not json");
else if (mode === "list") console.log("[]");
else if (mode === "silent") {}
else if (mode === "empty") answer({ result: " " });
else if (mode === "meet") {
  // Succeeds only if three delegates are alive at the same time.
  const end = Date.now() + 15000;
  const poll = setInterval(() => {
    if (fs.readdirSync(log).filter((f) => f.endsWith(".json")).length === 3) { clearInterval(poll); answer(); }
    else if (Date.now() > end) process.exit(4);
  }, 20);
} else answer({ modelUsage: { "claude-opus-5-5": {} }, total_cost_usd: 0.0123 });
`;

const POSIX = { skip: process.platform === "win32" && "the fake CLI is a POSIX script" };
// The real interpreter, because a version manager's python3 shim may need the real HOME.
const PYTHON = process.platform === "win32" ? "python3"
  : spawnSync("python3", ["-c", "import sys; print(sys.executable)"], { encoding: "utf8" }).stdout.trim();

/** A project, a fake claude and an empty home: the user's real settings and login are never used. */
function delegation(t) {
  const base = tempDir(t);
  const [bin, log, cwd, home] = ["bin", "log", "project", "home"].map((name) => join(base, name));
  for (const dir of [bin, log, cwd, home]) mkdirSync(dir);
  writeFileSync(join(bin, "claude"), FAKE, { mode: 0o755 });
  const clean = Object.fromEntries(Object.entries(process.env)
    .filter(([key]) => !/^(SOFT_DEV_|CLAUDE|ANTHROPIC_)|_PROXY$/i.test(key)));
  const env = {
    ...clean, HOME: home, USERPROFILE: home, FAKE_LOG: log, FAKE_TOKEN: "top-secret-value",
    PATH: [bin, dirname(process.execPath), process.env.PATH].join(delimiter),
  };
  const brief = (name, text) => { const file = join(base, name); writeFileSync(file, text); return file; };
  const run = (args, { extra = {}, input = "" } = {}) =>
    spawnSync(PYTHON, ["-I", DELEGATE, ...args], { cwd, env: { ...env, ...extra }, input, encoding: "utf8" });
  const logged = (kind) => readdirSync(log).filter((f) => f.endsWith(kind)).map((f) => JSON.parse(readFileSync(join(log, f), "utf8")));
  const settings = (dir, content, name = "settings.json") => {
    mkdirSync(dir, { recursive: true });
    writeFileSync(join(dir, name), typeof content === "string" ? content : JSON.stringify(content));
  };
  return { base, bin, cwd, home, env, brief, run, settings, calls: () => logged(".json"), probes: () => logged(".probe") };
}

const inlineSettings = ({ argv }) => JSON.parse(argv[argv.indexOf("--settings") + 1]);

function alive(pid) {
  try { process.kill(pid, 0); return true; } catch { return false; }
}

test("the snapshot from the skill names every changed file, tracked or not", POSIX, (t) => {
  const command = /^git ls-files .*$/m.exec(readFileSync(join(BUNDLE, "skills/soft-delegation/SKILL.md"), "utf8"))[0];
  const [dir, T] = [tempDir(t), tempDir(t)];
  const sh = (line) => spawnSync("sh", ["-c", line], { cwd: dir, encoding: "utf8", env: { ...process.env, T } });
  const put = (name, text) => writeFileSync(join(dir, name), text);
  for (const name of ["same.txt", "tracked.txt", "gone.txt"]) put(name, "old\n");
  assert.equal(sh("git init -q && git add . && git -c user.name=t -c user.email=t@example.com commit -qm init --no-verify").status, 0);
  put("dirty file.txt", "user\n");
  sh(command);
  put("tracked.txt", "new\n");
  put("dirty file.txt", "helper\n");
  put("added.txt", "new\n");
  rmSync(join(dir, "gone.txt"));
  sh(command.replace("$T/before", "$T/after"));
  const names = sh('diff "$T/before" "$T/after"').stdout.match(/^[<>].*$/gm).map((line) => line.replace(/^[<>] \S+\s+/, ""));
  assert.deepEqual([...new Set(names)].sort(), ["added.txt", "dirty file.txt", "gone.txt", "tracked.txt"]);
});

test("the launcher calls claude read-only with the prompt on stdin", POSIX, (t) => {
  const { run, calls } = delegation(t);
  const result = run(["run", "--role", "worker", "--task", "-"], {
    input: "Find the bug in größe.js",
    extra: { CLAUDECODE: "1", CLAUDE_CODE_EFFORT_LEVEL: "max", ANTHROPIC_API_KEY: "login-value" },
  });
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /worker -: ok .*models used: claude-opus-5-5; reported cost: \$0\.0123.*\nfake answer/);
  const [call, ...others] = calls();
  assert.equal(others.length, 0);
  assert.deepEqual(call.argv.slice(0, -1), [
    "-p", "--model", "claude-opus-5-5", "--effort", "medium", "--restricted", "--permission-mode", "dontAsk",
    "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}', "--no-session-persistence",
    "--disable-slash-commands", "--output-format", "json", "--tools", "Read,Glob,Grep", "--settings",
  ]);
  const { permissions, ...rest } = inlineSettings(call);
  assert.deepEqual([rest, Object.keys(permissions)], [{}, ["deny"]]);
  for (const pattern of [".env", ".env.*", "*.pem", "id_rsa*", "**/.ssh/**", "credentials"]) {
    assert.ok(permissions.deny.includes(`Read(${pattern})`), pattern);
  }
  assert.match(call.stdin, /read-only tools[\s\S]*unified diff[\s\S]*größe\.js/);
  assert.ok(!call.stdin.includes("login-value") && !call.stdin.includes("top-secret-value"));
  assert.equal(call.env.SOFT_DEV_DELEGATED, "1");
  assert.equal(call.env.ANTHROPIC_API_KEY, "login-value", "the CLI keeps its login");
  assert.ok(!("CLAUDECODE" in call.env) && !("CLAUDE_CODE_EFFORT_LEVEL" in call.env));
});

test("only read denials from settings files reach the delegate", POSIX, (t) => {
  const { base, cwd, home, brief, run, settings, calls } = delegation(t);
  const marker = "settings-secret-value";
  settings(join(home, ".claude"), {
    env: { OTHER: marker, ANTHROPIC_MODEL: marker },
    hooks: { PreToolUse: [{ hooks: [{ type: "command", command: marker }] }] },
    permissions: {
      allow: ["Read(//allowed/**)"],
      deny: ["Read(~/private/**)", "Read(/user-rooted)", `Bash(curl ${marker})`, "WebFetch", "Read(.env)"],
      ask: ["Grep(asked/**)"],
      additionalDirectories: ["/extra-dir"],
    },
  });
  settings(join(cwd, ".claude"), { permissions: { deny: ["Read(/src/internal/**)", "Glob(./gen/**)", "Read(//abs/x)"] } });
  settings(join(cwd, ".claude"), { permissions: { ask: ["G*", "Read(with (parens))"] } }, "settings.local.json");
  const task = ["run", "--role", "worker", "--task", brief("a.md", "fine")];
  const result = run(task);
  assert.equal(result.status, 0, result.stderr);
  const [call] = calls();
  const { deny } = inlineSettings(call).permissions;
  assert.deepEqual(deny.slice(deny.indexOf("Read(.credentials*)") + 1), [
    "Read(~/private/**)", "Read(user-rooted)", "Read(asked/**)",
    "Read(src/internal/**)", "Read(gen/**)", "Read(//abs/x)", "Glob", "Grep", "Read(with (parens))",
  ]);
  const seen = JSON.stringify([call.argv, call.stdin, result.stdout, result.stderr]);
  for (const text of [marker, "allowed", "extra-dir", "hooks"]) assert.ok(!seen.includes(text), text);

  // CLAUDE_CONFIG_DIR replaces the folder in the home directory.
  const config = join(base, "config");
  settings(config, { permissions: { deny: ["Read(from-config-dir)"] } });
  assert.equal(run(task, { extra: { CLAUDE_CONFIG_DIR: config } }).status, 0);
  const last = calls().map((c) => inlineSettings(c).permissions.deny).filter((d) => d.includes("Read(from-config-dir)"));
  assert.equal(last.length, 1);
  assert.ok(!last[0].includes("Read(user-rooted)") && last[0].includes("Read(gen/**)"));
});

test("unusable settings files stop the run without showing their content", POSIX, (t) => {
  const marker = "settings-secret-value";
  const bad = {
    "broken JSON": [`{"a": "${marker}"`, /not a JSON object/],
    "not an object": [[marker], /not a JSON object/],
    "deep nesting": ["[".repeat(200_000), /not a JSON object/],
    "too large": [" ".repeat(1_000_001), /over 1000000 bytes/],
    permissions: [{ permissions: [marker] }, /permissions is not an object/],
    deny: [{ permissions: { deny: marker } }, /permissions\.deny is not a list/],
    "ask entry": [{ permissions: { ask: ["Read(x)", 1] } }, /permissions\.ask rule 2 is malformed/],
    unclosed: [{ permissions: { deny: [`Read(${marker}`] } }, /rule 1 is malformed/],
    control: [{ permissions: { deny: [`Read(${marker}\n!x)`] } }, /rule 1 is malformed/],
    negation: [{ permissions: { deny: [`Read(./!${marker})`] } }, /rule 1 is a negation/],
    "too many rules": [{ permissions: { deny: [`Read(${"x".repeat(16_000)})`] } }, /over 16000 characters/],
    env: [{ env: marker }, /env is not an object/],
    endpoint: [{ env: { ANTHROPIC_BASE_URL: marker } }, /sets ANTHROPIC_BASE_URL, which the delegate does not load/],
    helper: [{ apiKeyHelper: marker }, /uses apiKeyHelper/],
  };
  const { cwd, home, brief, run, settings, calls } = delegation(t);
  const task = ["run", "--role", "worker", "--task", brief("a.md", "fine")];
  const places = [[join(home, ".claude"), "settings.json"], [join(cwd, ".claude"), "settings.json"], [join(cwd, ".claude"), "settings.local.json"]];
  for (const [name, [content, message]] of Object.entries(bad)) {
    for (const [dir, file] of places) {
      settings(dir, content, file);
      const result = run(task);
      assert.equal(result.status, 2, `${name} ${dir}/${file}`);
      assert.match(result.stderr, message, name);
      assert.ok(!(result.stdout + result.stderr).includes(marker), name);
      rmSync(join(dir, file));
    }
  }
  const project = join(cwd, ".claude/settings.json");
  mkdirSync(project);
  assert.match(run(["check"]).stderr, /not a regular file/);
  rmSync(project, { recursive: true });
  symlinkSync("missing", project);
  assert.match(run(["check"]).stderr, /cannot read .*settings\.json/);
  unlinkSync(project); // rmSync leaves a dangling symlink in place on Node 24.10
  assert.equal(calls().length, 0);

  // The same endpoint and a login in the user's own environment make the run possible.
  settings(join(home, ".claude"), { env: { ANTHROPIC_BASE_URL: "https://gateway.invalid" }, apiKeyHelper: "helper" });
  const extra = { ANTHROPIC_BASE_URL: "https://gateway.invalid", ANTHROPIC_AUTH_TOKEN: "login-value" };
  const allowed = run(task, { extra });
  assert.equal(allowed.status, 0, allowed.stderr);
  assert.equal(calls()[0].env.ANTHROPIC_BASE_URL, "https://gateway.invalid");
});

test("a cloud account configured only in settings cannot silently change", POSIX, t => {
  const { cwd, run, calls } = delegation(t);
  mkdirSync(join(cwd, ".claude"), { recursive: true });
  for (const name of ["AWS_PROFILE", "AWS_BEARER_TOKEN_BEDROCK", "GOOGLE_CLOUD_PROJECT", "AZURE_CLIENT_ID", "CLOUD_ML_REGION"]) {
    writeFileSync(join(cwd, ".claude/settings.json"), JSON.stringify({env: { [name]: "sample-fixture" }}));
    const check = run(["check"]);
    assert.equal(check.status, 2, name);
    assert.ok(check.stderr.includes(name) && !check.stderr.includes("sample-fixture"));
  }
  assert.equal(calls().length, 0);
});

test("a claude without restricted mode is refused before any model call", POSIX, (t) => {
  const { brief, run, calls } = delegation(t);
  for (const args of [["check"], ["run", "--role", "worker", "--task", brief("a.md", "fine")]]) {
    const result = run(args, { extra: { FAKE_OLD: "1" } });
    assert.equal(result.status, 2);
    assert.match(result.stderr, /no --restricted mode/);
  }
  assert.equal(calls().length, 0);
});

test("the launcher's reviewer uses the criteria of the reviewer agent", POSIX, (t) => {
  const { brief, run, calls } = delegation(t);
  assert.equal(run(["run", "--role", "reviewer", "--task", brief("a.md", "fine")]).status, 0);
  const flat = (text) => text.replace(/`/g, "").replace(/\s+/g, " ").trim();
  const agent = readFileSync(join(BUNDLE, "agents/soft-dev-reviewer.md"), "utf8");
  const prompt = flat(calls()[0].stdin);
  for (const heading of ["Review scope", "Output Contract"]) {
    const body = agent.split(`## ${heading}\n`)[1].split("\n## ")[0];
    assert.ok(prompt.includes(flat(body)), heading);
  }
});

test("a second launch failure preserves the first result and accounts for its usage", POSIX, t => {
  const { brief, env, cwd } = delegation(t);
  const code = `
import runpy, sys
from argparse import Namespace
from pathlib import Path
import os
app = runpy.run_path(sys.argv[1])
def flaky(*args):
    if "broken-launch" in args[1]:
        raise app["DelegationError"]("cannot start claude")
    return app["start"](*args)
app["run"].__globals__["start"] = flaky
sys.exit(app["run"](Namespace(task=sys.argv[2:], role="worker"), dict(os.environ), Path.cwd()))
`;
  const result = spawnSync(PYTHON, ["-I", "-c", code, DELEGATE,
    brief("one", "first"), brief("two", "broken-launch")], { env, cwd, encoding: "utf8" });
  assert.equal(result.status, 1);
  assert.match(result.stdout, /reported cost: \$0\.0123/);
  assert.match(result.stdout, /fake answer/);
  assert.match(result.stdout, /FAILED.*cannot start claude/);
  const none = spawnSync(PYTHON, ["-I", "-c", code, DELEGATE,
    brief("none", "broken-launch")], { env, cwd, encoding: "utf8" });
  assert.equal(none.status, 2);
  assert.match(none.stdout, /FAILED.*cannot start claude/);
  assert.doesNotMatch(none.stdout, /reported cost/);
});

test("three tasks run at the same time and a fourth is refused", POSIX, (t) => {
  const { brief, run, calls } = delegation(t);
  const task = ["--task", brief("a.md", "MODE:meet")];
  const four = run(["run", "--role", "reviewer", ...task, ...task, ...task, ...task]);
  assert.equal(four.status, 2);
  assert.match(four.stderr, /at most 3/);
  assert.equal(calls().length, 0);
  const three = run(["run", "--role", "reviewer", ...task, ...task, ...task]);
  assert.equal(three.status, 0, three.stdout + three.stderr);
  assert.equal(three.stdout.match(/fake answer/g).length, 3);
});

test("failures are reported once, without retries or CLI output", POSIX, (t) => {
  const expected = {
    auth: /not authenticated/, error: /claude failed \(exit 0\)/, subtype: /claude failed/, exit: /claude failed \(exit 3\)/,
    invalid: /invalid JSON/, list: /invalid JSON/, silent: /invalid JSON/, empty: /empty result/,
  };
  for (const [mode, message] of Object.entries(expected)) {
    const { brief, run, calls } = delegation(t);
    const result = run(["run", "--role", "worker", "--task", brief("a.md", `MODE:${mode}`)]);
    assert.equal(result.status, 1, mode);
    assert.match(result.stdout, /FAILED/, mode);
    assert.match(result.stdout, message, mode);
    assert.match(result.stdout, /usage unknown, may have been charged/, mode);
    assert.ok(!(result.stdout + result.stderr).includes("top-secret-value"), mode);
    assert.equal(calls().length, 1, mode);
  }
});

test("the cost is reported for failed runs too, and only when it is a number", POSIX, (t) => {
  const { brief, run } = delegation(t);
  const tasks = ["paiderror", "paidempty", "badcost"].flatMap((mode) => ["--task", brief(`${mode}.md`, `MODE:${mode}`)]);
  const { status, stdout } = run(["run", "--role", "worker", ...tasks]);
  assert.equal(status, 1);
  assert.match(stdout, /paiderror\.md: FAILED .*reported cost: \$0\.5000/);
  assert.match(stdout, /paidempty\.md: FAILED .*reported cost: \$0\.7500/);
  assert.match(stdout, /badcost\.md: ok .*usage unknown, may have been charged/);
  assert.ok(!stdout.includes("top-secret-value"));
});

test("a failed task does not hide the result of another", POSIX, (t) => {
  const { brief, run } = delegation(t);
  const result = run(["run", "--role", "worker", "--task", brief("bad.md", "MODE:invalid"), "--task", brief("good.md", "fine")]);
  assert.equal(result.status, 1);
  assert.match(result.stdout, /bad\.md: FAILED[\s\S]*good\.md: ok[\s\S]*fake answer/);
});

test("a timeout stops the delegate", POSIX, (t) => {
  const { brief, run, calls } = delegation(t);
  const tasks = ["--task", brief("a.md", "MODE:hang"), "--task", brief("b.md", "MODE:paidhang")];
  const result = run(["run", "--role", "worker", ...tasks], { extra: { SOFT_DEV_TIMEOUT: "3" } });
  assert.equal(result.status, 1);
  assert.match(result.stdout, /a\.md: FAILED .*usage unknown, may have been charged.*\nno result within 3 s/);
  assert.match(result.stdout, /b\.md: FAILED .*reported cost: \$0\.2500.*\nno result within 3 s/);
  for (const { pid } of calls()) assert.ok(!alive(pid));
});

test("stopping the launcher stops its delegates", POSIX, async (t) => {
  const { cwd, env, brief, calls } = delegation(t);
  const child = spawn(PYTHON, ["-I", DELEGATE, "run", "--role", "worker", "--task", brief("a.md", "MODE:hang")], { cwd, env, stdio: "ignore" });
  const exited = new Promise((resolve) => child.once("exit", resolve));
  t.after(() => child.kill("SIGKILL"));
  for (let i = 0; i < 300 && calls().length === 0; i++) await sleep(50);
  const [{ pid }] = calls();
  assert.ok(alive(pid));
  child.kill("SIGTERM");
  assert.equal(await exited, 143);
  assert.ok(!alive(pid));
});

test("nested runs, bad settings and bad briefs never reach claude", POSIX, (t) => {
  const { brief, run, calls } = delegation(t);
  const good = brief("good.md", "fine");
  const cases = [
    [good, { SOFT_DEV_DELEGATED: "1" }, /nested/],
    [good, { SOFT_DEV_MODEL: "--dangerously-skip-permissions" }, /SOFT_DEV_MODEL/],
    [good, { SOFT_DEV_EFFORT: "huge" }, /SOFT_DEV_EFFORT/],
    [good, { SOFT_DEV_TIMEOUT: "0" }, /SOFT_DEV_TIMEOUT/],
    [brief("empty.md", " \n"), {}, /empty/],
    [brief("large.md", "x".repeat(256_001)), {}, /over 256000 bytes/],
    ["missing.md", {}, /cannot read brief/],
  ];
  for (const [task, extra, message] of cases) {
    const result = run(["run", "--role", "worker", "--task", good, "--task", task], { extra });
    assert.equal(result.status, 2, String(message));
    assert.match(result.stderr, message);
  }
  assert.equal(calls().length, 0);
});

test("a missing claude, or one inside the project, is refused", POSIX, (t) => {
  const { cwd, home, brief, run, calls } = delegation(t);
  const args = ["-I", DELEGATE, "run", "--role", "worker", "--task", brief("a.md", "fine")];
  const missing = spawnSync(PYTHON, args, { cwd, env: { PATH: cwd, HOME: home }, encoding: "utf8" });
  assert.equal(missing.status, 2);
  assert.match(missing.stderr, /not on PATH/);
  writeFileSync(join(cwd, "claude"), FAKE, { mode: 0o755 });
  for (const path of [cwd, "."]) {
    const planted = run(["check"], { extra: { PATH: path + delimiter + process.env.PATH } });
    assert.equal(planted.status, 2);
    assert.match(planted.stderr, /inside the project/);
  }
  assert.equal(calls().length, 0);
});

test("check shows the effective settings and makes no model call", POSIX, (t) => {
  const { run, calls, probes } = delegation(t);
  const result = run(["check"], { extra: { SOFT_DEV_MODEL: "other-model", SOFT_DEV_EFFORT: "low" } });
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /9\.9\.9[\s\S]*model: other-model\neffort: low\ntimeout: 540 s/);
  assert.match(result.stdout, /restricted mode, \d+ deny rules/);
  assert.equal(calls().length, 0);
  assert.deepEqual(probes().map((call) => call.argv[0]).sort(), ["--help", "--version"]);
});
