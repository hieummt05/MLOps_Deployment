// Exercise the same standalone server layout used by the frontend Docker image.
import { spawn } from "node:child_process";
import { cp } from "node:fs/promises";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../", import.meta.url));
const output = join(root, ".next", "standalone");
await Promise.all([
  cp(join(root, ".next", "static"), join(output, ".next", "static"), { recursive: true }),
  cp(join(root, "public"), join(output, "public"), { recursive: true }),
]);
const server = spawn(process.execPath, [join(output, "server.js")], {
  cwd: root,
  stdio: "inherit",
  env: { ...process.env, PORT: "3100", HOSTNAME: "127.0.0.1" },
});
for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, () => server.kill(signal));
}
server.on("error", (error) => {
  console.error(error);
  process.exit(1);
});
server.on("exit", (code, signal) => process.exit(code ?? (signal === "SIGTERM" ? 0 : 1)));
