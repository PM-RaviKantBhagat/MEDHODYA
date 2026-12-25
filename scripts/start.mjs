// "npm start": runs the whole platform on this machine. Add "-- --production" for an optimised build.
import { spawn, spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const production = process.argv.includes("--production");
const shell = process.platform === "win32"; // npm and npx are .cmd files there
const API = "http://127.0.0.1:8000";
const WEB = "http://127.0.0.1:3000";

function stop(message) {
  console.error(`\n${message}`);
  process.exit(1);
}
function run(command, args, options = {}) {
  const result = spawnSync(command, args, { cwd: root, shell, stdio: "inherit", encoding: "utf8", ...options });
  if (result.status !== 0) stop(`"${command} ${args.join(" ")}" did not finish. The reason is above.`);
  return result.stdout;
}
const has = (command, args) => spawnSync(command, args, { shell, stdio: "ignore" }).status === 0;

if (Number(process.versions.node.split(".")[0]) < 22) stop("Node.js 22 or later is needed: https://nodejs.org");
if (!has("uv", ["--version"])) stop("uv is needed for the Python API: https://docs.astral.sh/uv/getting-started/installation/");
if (!has("docker", ["info"])) stop("Docker is needed and must be running: https://docs.docker.com/get-started/get-docker/");

console.log("1/4 Installing packages");
if (!existsSync(resolve(root, "node_modules/next"))) run("npm", ["ci"]);
run("uv", ["sync", "--quiet"]); // also fetches Python 3.13 if it is missing

console.log("2/4 Starting the local database and sign-in service (several minutes the first time)");
run("npx", ["--no", "supabase", "start"], { stdio: ["ignore", "ignore", "inherit"] });
run("npx", ["--no", "supabase", "migration", "up", "--local"], { stdio: ["ignore", "ignore", "inherit"] });
const local = JSON.parse(
  run("npx", ["--no", "supabase", "status", "-o", "json"], { stdio: ["ignore", "pipe", "ignore"] }),
);

const env = {
  ...process.env,
  NEXT_TELEMETRY_DISABLED: "1",
  // The password is the local-only one from supabase/seed.sql.
  MEDHODYA_DATABASE_URL: local.DB_URL.replace(/\/\/[^@]+@/, "//medhodya_api:local-development-only@"),
  MEDHODYA_SUPABASE_URL: local.API_URL,
  MEDHODYA_WEB_ORIGINS: WEB,
  NEXT_PUBLIC_API_URL: API,
  NEXT_PUBLIC_SUPABASE_URL: local.API_URL,
  NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY: local.PUBLISHABLE_KEY,
};

if (production) run("npm", ["run", "build", "-w", "apps/web"], { env });

console.log("3/4 Starting the API and the web app");
const reload = production ? [] : ["--reload", "--reload-dir", "apps/api"];
// Next.js is started without npm in between, so that stopping this script stops it too.
const next = resolve(root, "node_modules/next/dist/bin/next");
const children = [
  spawn("uv", ["run", "uvicorn", "medhodya.main:create_app", "--factory", "--port", "8000", ...reload], {
    cwd: root,
    env,
    stdio: "inherit",
  }),
  spawn(process.execPath, [next, production ? "start" : "dev", "--hostname", "127.0.0.1", "--port", "3000"], {
    cwd: resolve(root, "apps/web"),
    env,
    stdio: "inherit",
  }),
];

let stopping = false;
function shutdown(code) {
  if (stopping) return;
  stopping = true;
  for (const child of children) child.kill();
  process.exitCode = code;
}
for (const child of children) child.on("exit", (code) => shutdown(code ?? 0));
process.on("SIGINT", () => shutdown(0));
process.on("SIGTERM", () => shutdown(0));

const answers = (url) => fetch(url).then((r) => r.ok, () => false);
const deadline = Date.now() + 120_000;
while (!stopping && !((await answers(`${API}/api/v1/health`)) && (await answers(`${WEB}/en`)))) {
  if (Date.now() > deadline) {
    console.error("The API or the web app did not answer within two minutes. Look for errors above.");
    shutdown(1);
  }
  await new Promise((r) => setTimeout(r, 500));
}
if (!stopping)
  console.log(`
4/4 Ready
  Web app     ${WEB}
  API health  ${API}/api/v1/health
  Emails      ${local.MAILPIT_URL}  (nothing is really sent)
Press Ctrl+C to stop. The database keeps running; stop it with: npm run db:stop
`);
