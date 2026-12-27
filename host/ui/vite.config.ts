import tailwindcss from '@tailwindcss/vite'
import { fileURLToPath } from 'node:url'
import { svelte } from '@sveltejs/vite-plugin-svelte'
import { defineConfig } from 'vite'

// `npm run dev` uses the Rust host on port 8472 for data. The host only accepts
// pages it served itself, so the proxy drops the development server's origin.
const target = 'http://127.0.0.1:8472'
const headers = { origin: target }
export default defineConfig({
  plugins: [tailwindcss(), svelte()],
  resolve: { alias: { $lib: fileURLToPath(new URL('./src/lib', import.meta.url)) } },
  server: {
    proxy: {
      '/api': { target, changeOrigin: true, headers },
      '/ws': { target, changeOrigin: true, headers, ws: true },
    },
  },
})
