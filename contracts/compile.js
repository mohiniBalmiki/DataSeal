// Compiles DatasetRegistry.sol with solc-js and writes build/DatasetRegistry.json (abi + bytecode).
const fs = require("fs");
const path = require("path");
const solc = require("solc");

const source = fs.readFileSync(path.join(__dirname, "DatasetRegistry.sol"), "utf8");
const input = {
  language: "Solidity",
  sources: { "DatasetRegistry.sol": { content: source } },
  settings: { evmVersion: "paris", optimizer: { enabled: true, runs: 200 }, outputSelection: { "*": { "*": ["abi", "evm.bytecode.object"] } } },
};
const out = JSON.parse(solc.compile(JSON.stringify(input)));
const errors = (out.errors || []).filter((e) => e.severity === "error");
if (errors.length) { errors.forEach((e) => console.error(e.formattedMessage)); process.exit(1); }
const c = out.contracts["DatasetRegistry.sol"].DatasetRegistry;
fs.mkdirSync(path.join(__dirname, "build"), { recursive: true });
fs.writeFileSync(path.join(__dirname, "build", "DatasetRegistry.json"), JSON.stringify({ abi: c.abi, bytecode: "0x" + c.evm.bytecode.object }, null, 2));
console.log("Compiled DatasetRegistry -> build/DatasetRegistry.json");
