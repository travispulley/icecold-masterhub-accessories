#!/usr/bin/env bun
// Check GLB or glTF files against the glTF 2.0 specification with the Khronos glTF Validator.
//
//   bun tools/gltf/validate.ts FILE.glb [FILE ...] [--json]
//
// Prints the count of errors, warnings, infos and hints for each file and every error and
// warning in full; --json prints one JSON document instead. Exits 1 if any file has an error,
// 2 if it could not run. This knows nothing about a Part: it reads the files and
// writes nothing beside them.
// The validator (npm package gltf-validator, published by Khronos, no dependencies) is
// installed into tools/gltf/node_modules on first run, the only step that needs the network.

import { existsSync, readFileSync } from "node:fs";
import { join, dirname, basename } from "node:path";

const here = dirname(new URL(import.meta.url).pathname);
const args = process.argv.slice(2);
const asJson = args.includes("--json");
const files = args.filter((a) => !a.startsWith("--"));
if (!files.length || args.includes("--help") || args.includes("-h")) {
  console.log("usage: bun tools/gltf/validate.ts FILE.glb [FILE ...] [--json]");
  process.exit(files.length ? 0 : 2);
}

const packageDir = join(here, "node_modules", "gltf-validator");
if (!existsSync(join(packageDir, "package.json"))) {
  console.error("Installing gltf-validator into tools/gltf/node_modules (first run only) ...");
  const r = Bun.spawnSync(["bun", "install", "--frozen-lockfile"], { cwd: here, stdout: "ignore", stderr: "inherit" });
  if (r.exitCode !== 0 || !existsSync(join(packageDir, "package.json"))) {
    console.error("PROBLEM: could not install gltf-validator (bun install failed)");
    process.exit(2);
  }
}
const validator = (await import(join(packageDir, "index.js"))).default;
const version = JSON.parse(readFileSync(join(packageDir, "package.json"), "utf8")).version;

const SEVERITY = ["error", "warning", "info", "hint"];
const out: Record<string, unknown>[] = [];
let errors = 0;
for (const file of files) {
  let report;
  try {
    report = await validator.validateBytes(new Uint8Array(readFileSync(file)), {
      uri: basename(file),
      maxIssues: 0, // no limit
      // A file that points outside itself is reported, not followed.
      externalResourceFunction: (uri: string) => Promise.reject(`external resource ${uri} not read`),
    });
  } catch (e) {
    console.error(`PROBLEM: ${file}: ${e}`);
    process.exit(2);
  }
  const issues = report.issues;
  errors += issues.numErrors;
  out.push({
    file,
    validator: `gltf-validator ${version}`,
    errors: issues.numErrors,
    warnings: issues.numWarnings,
    infos: issues.numInfos,
    hints: issues.numHints,
    messages: issues.messages.map((m: { severity: number; code: string; message: string; pointer?: string }) => ({
      severity: SEVERITY[m.severity],
      code: m.code,
      message: m.message,
      pointer: m.pointer ?? null,
    })),
    info: report.info,
  });
}

if (asJson) {
  console.log(JSON.stringify(out.length === 1 ? out[0] : out, null, 1));
} else {
  for (const r of out as any[]) {
    console.log(`${r.file}: ${r.errors} errors, ${r.warnings} warnings, ${r.infos} infos, ${r.hints} hints (${r.validator})`);
    for (const m of r.messages) {
      if (m.severity === "error" || m.severity === "warning") {
        console.log(`  ${m.severity} ${m.code}: ${m.message}${m.pointer ? `  at ${m.pointer}` : ""}`);
      }
    }
  }
}
process.exit(errors ? 1 : 0);
