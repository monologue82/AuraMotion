import { defineConfig } from 'vite';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  resolve: {
    alias: {
      'reze-engine': path.resolve(__dirname, 'static/reze-engine/index.js'),
      '@fred3d/ammo': path.resolve(__dirname, 'static/reze-engine/node_modules/@fred3d/ammo/dist/index.js')
    }
  },
  build: {
    lib: {
      entry: path.resolve(__dirname, 'src/viewer-entry.js'),
      name: 'RezeViewer',
      fileName: 'reze-viewer',
      formats: ['es']
    },
    rollupOptions: {
      output: {
        globals: {}
      }
    }
  }
});
