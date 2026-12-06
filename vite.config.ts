import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  // 后端端口与 .env 的 PORT 保持一致，避免与其它本地服务（如 Gotify 占用 8000）冲突
  const env = loadEnv(mode, process.cwd(), '')
  // 允许用 VITE_API_PORT 临时覆盖，便于在端口被占用时做本地验收
  const apiPort = process.env.VITE_API_PORT || env.VITE_API_PORT || env.PORT || '8000'

  return {
    plugins: [react()],
    server: {
      host: '0.0.0.0',
      port: 5173,
      proxy: {
        '/api': {
          target: `http://localhost:${apiPort}`,
          changeOrigin: true,
          ws: true,
        },
      },
    },
  }
})
