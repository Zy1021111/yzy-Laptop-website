import { defineConfig, globalIgnores } from "eslint/config";
import { FlatCompat } from "@eslint/eslintrc";
import { dirname } from "node:path";
import { fileURLToPath } from "node:url";

const compat = new FlatCompat({ baseDirectory: dirname(fileURLToPath(import.meta.url)) });

export default defineConfig([
  globalIgnores([".next/**", "node_modules/**", "**/.pytest_cache/**", "**/.pytest-tmp/**", "**/.venv/**", "**/__pycache__/**"]),
  ...compat.extends("next/core-web-vitals"),
]);
