import { mkdir, copyFile, access } from "node:fs/promises";

const files = ["index.html", "manifest.webmanifest", "sw.js", "icon.svg"];
const models = ["wishtree_ultra.glb", "caythong.glb", "christmas_interactive.glb"];
await mkdir("www", { recursive: true });
for (const file of files) await copyFile(file, `www/${file}`);
for (const model of models) {
  try { await access(model); } catch { continue; }
  await copyFile(model, `www/${model}`);
}
console.log("Prepared bundled website in www/");
