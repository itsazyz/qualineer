// Cross-platform helper for the Python API: `node scripts/api.mjs <setup|serve|test|catalog>`.
// Uses backend/.venv when it exists; set PYTHON to override the interpreter used for setup.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const apiDir = join(root, "backend");
const win = process.platform === "win32";
const venvPython = join(apiDir, ".venv", win ? "Scripts" : "bin", win ? "python.exe" : "python");
const python = existsSync(venvPython) ? venvPython : process.env.PYTHON || (win ? "python" : "python3");

function run(cmd, args, cwd = apiDir) {
  const r = spawnSync(cmd, args, { cwd, stdio: "inherit" });
  if (r.status !== 0) process.exit(r.status ?? 1);
}

const task = process.argv[2] ?? "serve";
if (task === "setup") {
  run(process.env.PYTHON || (win ? "python" : "python3"), ["-m", "venv", ".venv"]);
  run(venvPython, ["-m", "pip", "install", "-r", join(root, "requirements.txt"), "pytest", "httpx"]);
} else if (task === "serve") {
  run(python, ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", process.env.API_PORT || "43155", "--reload"]);
} else if (task === "test") {
  run(python, ["-m", "pytest", "-q"]);
} else if (task === "catalog") {
  run(python, ["scripts/export_catalog.py"]);
} else {
  console.error(`Unknown task "${task}". Use setup, serve, test or catalog.`);
  process.exit(1);
}
