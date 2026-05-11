/** Vite 构建配置：Vue 插件、路径别名、开发代理、代码分割。 */
import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';
import { resolve } from 'path';

export default defineConfig({
    base: '/',
    plugins: [vue()],
    resolve: {
        alias: {
            '@': resolve(__dirname, 'src'),
        },
    },
    // 配置开发服务器，设置端口、自动打开浏览器、API 代理
    server: {
        port: 5173,
        open: true,  // 启动时自动打开浏览器
        proxy: {
            '/api': {
                target: 'http://127.0.0.1:5000',  // 开发时将 API 请求转发到 Flask 后端
                changeOrigin: true,
            },
        },
    },
    build: {
        target: 'es2015',
        rollupOptions: {
            output: {
                manualChunks: {
                    echarts: ['echarts'],  // 将 echarts 单独打包，减小首屏体积
                },
            },
        },
    },
    optimizeDeps: {
        esbuildOptions: {
            target: 'es2015',
        },
    }
});
