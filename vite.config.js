import { defineConfig } from 'vite';
// share previews need absolute image links; Vercel provides the public host at build time
const host = process.env.VERCEL_PROJECT_PRODUCTION_URL;
const share = { name: 'share', transformIndexHtml: { order: 'post', handler: h => host ? h.replace(/content="[./]*og\.jpg"/g, `content="https://${host}/og.jpg"`) : h } };
export default defineConfig({ base: './', plugins: [share], build: { target: 'es2022', chunkSizeWarningLimit: 1500 }, worker: { format: 'es' } });
