import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react({
      // 新版 @vitejs/plugin-react 已原生支持 React 19
    }),
  ],
  base: './',
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: './src/test/setup.js',
    include: ['src/**/*.{test,spec}.{js,mjs,cjs,ts,mts,cts,jsx,tsx}'],
  },
  server: {
    port: 5173,
    host: '0.0.0.0',
    https: false,
    allowedHosts: ['neva-hyperpure-suspensefully.ngrok-free.dev'],
    proxy: {
      // 前端 /api/* 代理到 FastAPI 后端（端口 8080），解决跨域问题
      '/api': {
        target: 'http://localhost:8080',
        changeOrigin: true,
      },
      // 浏览器开发时 ASR 也需要代理（端口 8001）
      '/asr': {
        target: 'http://localhost:8001',
        changeOrigin: true,
      },
    },
  },
})
