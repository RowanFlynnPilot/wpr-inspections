import { defineConfig } from 'vite'

// base './' so the build works at any path: GitHub Pages project sites and iframes.
// The embed is written in JSX and runs on Preact (see DECISIONS.md, "Preact").
export default defineConfig({
  base: './',
  oxc: { jsx: { runtime: 'automatic', importSource: 'preact' } },
  server: { port: 5173, strictPort: true },
})
