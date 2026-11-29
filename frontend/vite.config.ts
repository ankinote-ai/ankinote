import { fileURLToPath, URL } from "node:url";

import { svelte } from "@sveltejs/vite-plugin-svelte";
import { defineConfig, type Plugin } from "vite";

import tokens from "../src/ankinote/themes/palettes.json";
import { paletteFallbackCss, savedPaletteScript } from "./src/lib/paletteFallback";

const pkg = (p: string) => fileURLToPath(new URL(p, import.meta.url));

/** The first paint's colours, from palettes.json: the default, then a saved choice. */
const paletteFallback: Plugin = {
  name: "ankinote-palette-fallback",
  transformIndexHtml: () => [
    {
      tag: "style",
      attrs: { id: "palette-fallback" },
      children: paletteFallbackCss(tokens),
      injectTo: "head",
    },
    { tag: "script", children: savedPaletteScript(tokens), injectTo: "head" },
  ],
};

export default defineConfig({
  plugins: [svelte(), paletteFallback],
  resolve: {
    alias: {
      // Design tokens live in the Python package so card CSS can use them too.
      $themes: pkg("../src/ankinote/themes"),
    },
  },
  server: {
    port: 5173,
    fs: { allow: [pkg(".."), pkg("../src/ankinote/themes")] },
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
  build: {
    outDir: pkg("../src/ankinote/web/dist"),
    emptyOutDir: true,
  },
});
