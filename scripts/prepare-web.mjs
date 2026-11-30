import { mkdir, copyFile } from "node:fs/promises";

const files = ["index.html", "manifest.webmanifest", "sw.js", "icon.svg"];
await mkdir("www", { recursive: true });
for (const file of files) await copyFile(file, `www/${file}`);
console.log("Prepared bundled website in www/");
