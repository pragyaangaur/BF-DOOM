// Runs the compiled Brainfuck. After each frame the program pauses, onFrame
// shows the picture, and the reply [milliseconds, key events] lets it go on.
export async function start(module, wad, onFrame, onText = () => {}) {
  let x, paused = null, reply = 0;
  const env = {
    text: onText,
    frame() {
      if (x.asyncify_get_state() === 2) { x.asyncify_stop_rewind(); return reply; }
      const at = x.stack_at();
      new Uint32Array(x.memory.buffer, at, 2).set([at + 8, at + (1 << 20)]);
      paused = at; x.asyncify_start_unwind(at); return 0;
    },
  };
  x = (await WebAssembly.instantiate(module, { env })).exports;
  new Uint8Array(x.memory.buffer).set(wad, x.file_at());
  x.run(wad.length);
  while (paused !== null) {
    x.asyncify_stop_unwind(); const at = paused; paused = null;
    const m = new Uint8Array(x.memory.buffer);
    const r = await onFrame(m.subarray(x.px_at(), x.px_at() + 64000), m.subarray(x.pal_at(), x.pal_at() + 768));
    if (!r) return;
    const keys = r[1].slice(0, 250);
    m.set([r[0] & 255, r[0] >> 8, keys.length, ...keys.flat()], x.reply_at()); reply = 3 + 2 * keys.length;
    x.asyncify_start_rewind(at); x.run(wad.length);
  }
}
