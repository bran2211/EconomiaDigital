import { defineConfig } from 'astro/config';
import svelte from '@astrojs/svelte';
import tailwind from '@astrojs/tailwind';
import node from '@astrojs/node';

export default defineConfig({
  site: 'http://localhost:8000',
  integrations: [svelte(), tailwind()],
  output: 'server',
  adapter: node({
    mode: 'standalone'
  }),
  server: {
    host: '0.0.0.0',
    port: 4321
  },
  vite: {
    resolve: {
      alias: {
        '$lib': '/src/lib'
      }
    },
    optimizeDeps: {
      include: ['lucide-svelte', 'js-cookie'],
      force: false
    },
    build: {
      rollupOptions: {
        output: {
          manualChunks: {
            'vendor': ['svelte', 'astro'],
            'ui': ['lucide-svelte']
          }
        }
      }
    },
    server: {
      hmr: {
        overlay: false
      },
      watch: {
        ignored: ['**/node_modules/**', '**/.git/**']
      },
      proxy: {
        '/api': {
          target: 'http://localhost:8000',
          changeOrigin: true,
          followRedirects: true,
          rewrite: (path) => path.replace(/^\/api/, ''),
          configure: (proxy, options) => {
            proxy.on('error', (err, req, res) => {
              // Silenciar errores de proxy en desarrollo
            });
            proxy.on('proxyReq', (proxyReq, req, res) => {
              // Silenciar logs de proxy
            });
          },
        }
      }
    }
  }
});