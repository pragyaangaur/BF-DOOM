/* The browser host. JavaScript does the drawing, the keys and the waiting. */
#include "host.h"
__attribute__((import_module("env"), import_name("frame"))) int js_frame(void);
__attribute__((import_module("env"), import_name("text"))) void js_text(int c);
static uint8_t file[8 << 20];
__attribute__((export_name("file_at"))) void *file_at(void) { return file; }
__attribute__((export_name("px_at"))) void *px_at(void) { return px; }
__attribute__((export_name("pal_at"))) void *pal_at(void) { return pal; }
__attribute__((export_name("reply_at"))) void *reply_ptr(void) { return reply; }
static uint8_t stack_[1 << 20];
__attribute__((export_name("stack_at"))) void *stack_at(void) { return stack_; }
static void text(int c) { js_text(c); }
static void next_frame(void) { reply_n = js_frame(); }
__attribute__((export_name("run"))) void run(int n) { wad = file; wad_size = n; bf_main(); }
void *memcpy(void *d, const void *s, unsigned long n) { __asm__("local.get %0\n local.get %1\n local.get %2\n memory.copy 0, 0" :: "r"(d), "r"(s), "r"(n)); return d; }
