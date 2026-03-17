import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // 打包为 Android App 时资源路径必须相对，否则 WebView 可能 404
  base: './',
  server: {
    // 暴露到局域网，方便模拟器(10.0.2.2)和真机通过 Network 地址访问
    host: true,
  },
})
