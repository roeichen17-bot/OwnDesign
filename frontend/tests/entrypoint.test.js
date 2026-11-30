import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

const script = new URL("../docker-entrypoint.sh", import.meta.url).pathname.replace(/^\/(\w:)/, "$1");
const gitSh = "C:\\Program Files\\Git\\bin\\sh.exe";
const sh = process.platform === "win32" && existsSync(gitSh) ? gitSh : "sh";
const good = {
  API_URL: "https://backend-dev.up.railway.app",
  SUPABASE_URL: "https://abcdefgh.supabase.co",
  SUPABASE_PUBLISHABLE_KEY: "sb_publishable_AbC-123_x",
};

function run(vars) {
  const out = join(mkdtempSync(join(tmpdir(), "entry-")), "config.js");
  const env = { PATH: process.env.PATH, CONFIG_OUT: out, ...vars };
  const result = spawnSync(sh, [script, "true"], { env, encoding: "utf8" });
  return { status: result.status, stderr: result.stderr, config: existsSync(out) ? readFileSync(out, "utf8") : null };
}

test("writes config.js from the environment and runs the command", () => {
  const { status, config } = run(good);
  assert.equal(status, 0);
  assert.match(config, /apiUrl: "https:\/\/backend-dev\.up\.railway\.app"/);
  assert.match(config, /supabaseUrl: "https:\/\/abcdefgh\.supabase\.co"/);
  assert.match(config, /supabasePublishableKey: "sb_publishable_AbC-123_x"/);
});

test("refuses to start when a variable is missing or empty", () => {
  for (const name of Object.keys(good)) {
    for (const value of [undefined, ""]) {
      const vars = { ...good, [name]: value };
      if (value === undefined) delete vars[name];
      const { status, stderr, config } = run(vars);
      assert.notEqual(status, 0, `${name}=${value}`);
      assert.match(stderr, new RegExp(name));
      assert.equal(config, null);
    }
  }
});

test("rejects values that could break out of the JavaScript string", () => {
  const bads = ['x"; alert(1); "', "a;b", "a b", "a`b", "$(id)", "a\\b", "<script>"].map((v) => `https://${v}`);
  // A clean first line must not let a second line through.
  bads.push('https://ok.example\n";alert(1)//', "https://ok.example\n");
  for (const bad of bads) {
    const { status, config } = run({ ...good, API_URL: bad });
    assert.notEqual(status, 0, JSON.stringify(bad));
    assert.equal(config, null);
  }
});

test("the two URLs must use https", () => {
  for (const name of ["API_URL", "SUPABASE_URL"]) {
    for (const bad of ["http://backend.example", "backend.example", "javascript:alert(1)//", "https:", "https://", "https://backend.example/"]) {
      const { status, config } = run({ ...good, [name]: bad });
      assert.notEqual(status, 0, `${name}=${bad}`);
      assert.equal(config, null);
    }
  }
});

test("the stderr of a rejected value does not echo the value", () => {
  const { stderr } = run({ ...good, SUPABASE_PUBLISHABLE_KEY: "secret value" });
  assert.doesNotMatch(stderr, /secret value/);
});
