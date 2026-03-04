import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';

export default defineConfig({
  plugins: [react()],
  base: './', // important for Electron
  build: {
    outDir: 'dist', // default is dist
    rollupOptions: {
      input: path.resolve(__dirname, 'index.html'),
    },
  },
});