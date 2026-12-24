import { defineConfig } from 'vite';
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync } from 'node:fs';
// browsers keep tiles and models for a day; a content hash in their address stops an old copy meeting new code
const ver = d => { const h = createHash('sha1'); for (const f of readdirSync(`public/${d}`).sort()) h.update(f).update(readFileSync(`public/${d}/${f}`)); return h.digest('hex').slice(0, 8); };
// share previews need absolute image links; Vercel provides the public host at build time
const host = process.env.VERCEL_PROJECT_PRODUCTION_URL;
const share = { name: 'share', transformIndexHtml: { order: 'post', handler: h => host ? h.replace(/content="[./]*og\.jpg"/g, `content="https://${host}/og.jpg"`) : h } };
export default defineConfig({ base: './', define: { __VC: JSON.stringify(ver('c')), __VM: JSON.stringify(ver('m')), __VT: JSON.stringify(ver('t')) }, plugins: [share], build: { target: 'es2022', chunkSizeWarningLimit: 1500 }, worker: { format: 'es' } });
