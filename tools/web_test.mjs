// Run by check.sh. Compare the WebAssembly build with the frame hashes from tools/check.sh.
import { readFileSync } from 'fs'; import { createHash } from 'crypto'; import { start } from '../web/bfdoom.js';
const want = readFileSync('build/out/bdemo_hashes.txt', 'utf8').trim().split('\n'), n = 1500; let i = 0, bad = 0; const t = Date.now();
await start(await WebAssembly.compile(readFileSync('build/web/doom.wasm')), readFileSync('build/doom1.wad'), async (px, pal) => {
  if (createHash('sha256').update(pal).update(px).digest('hex') !== want[i]) bad++;
  return ++i < n && [29, []];
});
console.log(`web: ${i} frames, ${bad} differ, ${(i * 1000 / (Date.now() - t)).toFixed(0)} frames per second`); process.exit(bad ? 1 : 0);
