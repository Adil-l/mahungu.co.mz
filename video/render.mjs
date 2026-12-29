#!/usr/bin/env node
// Faz o vídeo vertical de uma notícia.
//   node video/render.mjs video/historias/viajantes.json --fotos <pasta> --saida reel.mp4 [--som som.wav]
//   node video/render.mjs ... --quadros 0,2.5,6 --saida pasta      (só imagens paradas)
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { resolve, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const { chromium } = createRequire(import.meta.url)('playwright');
const [ficheiro, ...r] = process.argv.slice(2);
const op = n => { const i = r.indexOf('--' + n); return i < 0 ? null : r[i + 1]; };
const h = JSON.parse(readFileSync(ficheiro)), FPS = 30, saida = op('saida') || h.chave + '.mp4';
const b = await chromium.launch({ args: ['--allow-file-access-from-files'] });
const abrir = async () => {
const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
p.on('pageerror', e => { console.error(String(e)); process.exitCode = 1; });
await p.goto(pathToFileURL(resolve(dirname(fileURLToPath(import.meta.url)), 'reel.html')).href);
await p.evaluate(([h, f]) => preparar(h, f), [h, pathToFileURL(resolve(op('fotos') || '.')).href]);
return async t => Buffer.from(await p.evaluate(t => { seek(t); return document.getElementById('c').toDataURL('image/jpeg', .95).split(',')[1]; }, t), 'base64');
};
// três páginas a desenhar ao mesmo tempo; os quadros saem sempre por ordem
const paginas = await Promise.all(Array.from({ length: op('quadros') ? 1 : 3 }, abrir)), quadro = paginas[0];
if (op('quadros')) {
  mkdirSync(saida, { recursive: true });
  for (const t of op('quadros').split(',')) writeFileSync(`${saida}/q${t}.jpg`, await quadro(+t));
} else {
  const som = op('som');
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', FPS, '-i', '-', ...(som ? ['-i', som] : []),
    '-vf', 'scale=in_color_matrix=bt601:in_range=pc:out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-crf', '22', '-maxrate', '12M', '-bufsize', '24M', '-g', '60', '-preset', 'medium', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
    ...(som ? ['-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-shortest'] : []), '-movflags', '+faststart', saida].map(String), { stdio: ['pipe', 'inherit', 'inherit'] });
  const n = Math.round(h.fim * FPS);
  for (let i = 0; i < n; i += paginas.length)
    for (const q of await Promise.all(paginas.map((f, k) => i + k < n ? f((i + k) / FPS) : null)))
      if (q && !ff.stdin.write(q)) await once(ff.stdin, 'drain');
  ff.stdin.end();
  const [cod] = await once(ff, 'close'); if (cod) process.exitCode = cod;
}
await b.close();
