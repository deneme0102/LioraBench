import { defineConfig } from "vite";
export default defineConfig({
  build: { license: { fileName: "third-party-licenses.md" } },
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
});
