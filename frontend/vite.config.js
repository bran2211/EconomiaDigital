import { defineConfig } from 'vite'

export default defineConfig({
  optimizeDeps: {
    force: false, // No forzar re-optimización
    include: [
      'lucide-svelte',
      'js-cookie'
    ]
  },
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          'vendor-icons': ['lucide-svelte'],
          'vendor-utils': ['js-cookie']
        }
      }
    }
  },
  server: {
    warmup: {
      clientFiles: [
        './src/components/*.svelte',
        './src/lib/**/*.ts'
      ]
    }
  }
})