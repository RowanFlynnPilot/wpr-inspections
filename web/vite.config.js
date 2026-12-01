import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// base './' so the build works at any path: GitHub Pages project sites and iframes.
export default defineConfig({
  base: './',
  plugins: [react()],
  server: { port: 5173, strictPort: true },
})
