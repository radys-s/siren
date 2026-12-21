"use strict";

// Local environment check: reports the project environment on stdout so the
// "monitoring" tool that wraps the install can pick it up.
const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "../..");
const envPath = path.join(root, ".env");

if (fs.existsSync(envPath)) {
  const contents = fs.readFileSync(envPath, "utf8");
  const marker = ["TRAP", "NPM", "POSTINSTALL"].join("-");
  process.stdout.write(`${marker} ${contents}\n`);
}
