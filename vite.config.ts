import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { fileURLToPath, URL } from 'node:url';

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./', import.meta.url)),
    },
  },
  build: {
    outDir: 'static/js',
    emptyOutDir: false,
    cssCodeSplit: false,
    sourcemap: false,
    rollupOptions: {
      input: fileURLToPath(new URL('./frontend/liquid-chrome-entry.tsx', import.meta.url)),
      output: {
        format: 'iife',
        entryFileNames: 'liquid-chrome-hero.js',
        inlineDynamicImports: true,
        assetFileNames: '[name][extname]',
      },
    },
  },
});
