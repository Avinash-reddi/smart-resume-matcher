import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, '.', 'MATCHER_')
  const proxy = {
    '/api': {
      target: env.MATCHER_BACKEND_URL || 'http://127.0.0.1:8000',
      changeOrigin: true,
      rewrite: path => path.replace(/^\/api/, ''),
    },
  }
  return { plugins: [react()], server: { proxy }, preview: { proxy } }
})
