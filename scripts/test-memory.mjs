// Each node:test worker gets its own entries and retrieval log.
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const dir = mkdtempSync(join(tmpdir(), "rcm-test-memory-"));
process.env.RCM_MEMORY_DIR = dir;
process.once("exit", () => rmSync(dir, { recursive: true, force: true }));
