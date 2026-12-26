/* The small part of the C library that the engine uses. */
#include <stddef.h>
#include <stdint.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <errno.h>
int errno;
/* The four extra instructions of the Brainfuck CPU. */
void port_out(int c) { __asm__ volatile(".insn r 0x0b,0,0,x0,%0,x0" :: "r"(c)); }
void port_out4(uint32_t w) { __asm__ volatile(".insn r 0x0b,3,0,x0,%0,x0" :: "r"(w)); }
int port_in(void) { int r; __asm__ volatile(".insn r 0x0b,1,0,%0,x0,x0" : "=r"(r)); return r; }
void port_halt(void) { __asm__ volatile(".insn r 0x0b,2,0,x0,x0,x0"); }
void port_flush(void) {}
/* The image builder fills these in. */
extern unsigned char __wad_start[];
unsigned char *port_wad = __wad_start;
__attribute__((section(".patch"), used)) unsigned int port_wad_size = 1;
__attribute__((section(".patch"), used)) char port_cmdline[252] = "x";
#define RAM_TOP 0xff0000u
static uint32_t brk_;
void doomgeneric_Create(int, char **); void doomgeneric_Tick(void);
__attribute__((naked, section(".text.start"))) void _start(void) { __asm__ volatile("li sp,0xfffff0\n j port_main"); }
__attribute__((used)) void port_main(void) {
    static char *argv[32]; int argc = 0; char *p = port_cmdline;
    brk_ = ((uint32_t)port_wad + port_wad_size + 15) & ~15u;
    argv[argc++] = "doom"; argv[argc++] = "-iwad"; argv[argc++] = "doom1.wad";
    while (*p && argc < 31) { while (*p == ' ') *p++ = 0; if (!*p) break; argv[argc++] = p; while (*p && *p != ' ') p++; }
    doomgeneric_Create(argc, argv); for (;;) doomgeneric_Tick();
}
/* Integer division, one bit at a time. */
uint32_t __udivsi3(uint32_t n, uint32_t d);
static inline uint32_t udm(uint32_t n, uint32_t d, uint32_t *rem) {
    uint32_t q = 0, k = 0;
    if (!d) { *rem = n; return ~0u; }
    if (n < d) { *rem = n; return 0; }
    while (!(d & 0x80000000u) && (d << 1) <= n) { d <<= 1; k++; }
    for (;;) { q <<= 1; if (n >= d) { n -= d; q |= 1; } if (!k--) break; d >>= 1; }
    *rem = n; return q;
}
uint32_t __udivsi3(uint32_t n, uint32_t d) { uint32_t r; return udm(n, d, &r); }
uint32_t __umodsi3(uint32_t n, uint32_t d) { uint32_t r; udm(n, d, &r); return r; }
int32_t __divsi3(int32_t a, int32_t b) { uint32_t r, q = udm(a < 0 ? -(uint32_t)a : a, b < 0 ? -(uint32_t)b : b, &r); return (a ^ b) < 0 ? -q : q; }
int32_t __modsi3(int32_t a, int32_t b) { uint32_t r; udm(a < 0 ? -(uint32_t)a : a, b < 0 ? -(uint32_t)b : b, &r); return a < 0 ? -r : r; }
/* Only FixedDiv needs this, and its divisor always fits in 32 bits. */
int64_t __divdi3(int64_t a, int64_t b) {
    int neg = (a < 0) ^ (b < 0);
    uint64_t n = a < 0 ? -(uint64_t)a : a; uint32_t d = b < 0 ? -(uint32_t)b : (uint32_t)b;
    uint32_t hi = n >> 32, lo = (uint32_t)n, r = 0, qh = 0, ql = 0; int i;
    if (hi) qh = udm(hi, d, &r);
    for (i = 0; i < 32; i++) {
        uint32_t c = r >> 31; r = (r << 1) | (lo >> 31); lo <<= 1; ql <<= 1;
        if (c || r >= d) { r -= d; ql |= 1; }
    }
    uint64_t q = ((uint64_t)qh << 32) | ql; return neg ? -q : q;
}
/* Memory and strings. */
void *memcpy(void *d, const void *s, size_t n) {
    unsigned char *a = d; const unsigned char *b = s;
    while (n >= 16) { uint32_t w = ((uint32_t *)b)[0], x = ((uint32_t *)b)[1], y = ((uint32_t *)b)[2], z = ((uint32_t *)b)[3];
        ((uint32_t *)a)[0] = w; ((uint32_t *)a)[1] = x; ((uint32_t *)a)[2] = y; ((uint32_t *)a)[3] = z; a += 16; b += 16; n -= 16; }
    while (n >= 4) { *(uint32_t *)a = *(uint32_t *)b; a += 4; b += 4; n -= 4; }
    while (n--) *a++ = *b++; return d;
}
void *memmove(void *d, const void *s, size_t n) {
    unsigned char *a = d; const unsigned char *b = s;
    if (a <= b || a >= b + n) return memcpy(d, s, n);
    while (n--) a[n] = b[n]; return d;
}
void *memset(void *d, int c, size_t n) {
    unsigned char *a = d; uint32_t w = (c & 255) * 0x01010101u;
    while (n >= 16) { ((uint32_t *)a)[0] = w; ((uint32_t *)a)[1] = w; ((uint32_t *)a)[2] = w; ((uint32_t *)a)[3] = w; a += 16; n -= 16; }
    while (n--) *a++ = c; return d;
}
int memcmp(const void *x, const void *y, size_t n) { const unsigned char *a = x, *b = y; for (; n--; a++, b++) if (*a != *b) return *a - *b; return 0; }
size_t strlen(const char *s) { size_t n = 0; while (s[n]) n++; return n; }
char *strcpy(char *d, const char *s) { char *r = d; while ((*d++ = *s++)); return r; }
char *strncpy(char *d, const char *s, size_t n) { size_t i = 0; for (; i < n && s[i]; i++) d[i] = s[i]; for (; i < n; i++) d[i] = 0; return d; }
char *strcat(char *d, const char *s) { strcpy(d + strlen(d), s); return d; }
int toupper(int c) { return c >= 'a' && c <= 'z' ? c - 32 : c; }
int tolower(int c) { return c >= 'A' && c <= 'Z' ? c + 32 : c; }
int isspace(int c) { return c == ' ' || (c >= 9 && c <= 13); }
int isdigit(int c) { return c >= '0' && c <= '9'; }
int isprint(int c) { return c >= 32 && c < 127; }
int isalpha(int c) { c = tolower(c); return c >= 'a' && c <= 'z'; }
int isalnum(int c) { return isalpha(c) || isdigit(c); }
int strncmp(const char *a, const char *b, size_t n) { for (; n; n--, a++, b++) { int d = (unsigned char)*a - (unsigned char)*b; if (d || !*a) return d; } return 0; }
int strcmp(const char *a, const char *b) { return strncmp(a, b, ~0u); }
int strncasecmp(const char *a, const char *b, size_t n) { for (; n; n--, a++, b++) { int d = tolower((unsigned char)*a) - tolower((unsigned char)*b); if (d || !*a) return d; } return 0; }
int strcasecmp(const char *a, const char *b) { return strncasecmp(a, b, ~0u); }
char *strchr(const char *s, int c) { for (;; s++) { if (*s == (char)c) return (char *)s; if (!*s) return 0; } }
char *strrchr(const char *s, int c) { const char *r = 0; for (;; s++) { if (*s == (char)c) r = s; if (!*s) return (char *)r; } }
char *strstr(const char *h, const char *n) { size_t l = strlen(n); for (; *h; h++) if (!strncmp(h, n, l)) return (char *)h; return l ? 0 : (char *)h; }
/* A bump allocator. The engine has its own zone allocator on top. */
void *malloc(size_t n) { n = (n + 15) & ~15u; if (n + 16 > RAM_TOP - brk_) return 0; uint32_t *p = (uint32_t *)brk_; p[0] = n; brk_ += n + 16; return p + 4; }
void free(void *p) { if (p) { uint32_t *h = (uint32_t *)p - 4; if ((uint32_t)p + h[0] == brk_) brk_ = (uint32_t)h; } }
void *calloc(size_t a, size_t b) { void *p = malloc(a * b); if (p) memset(p, 0, a * b); return p; }
void *realloc(void *p, size_t n) { if (!p) return malloc(n); uint32_t o = ((uint32_t *)p)[-4]; if (n <= o) return p; void *q = malloc(n); if (q) memcpy(q, p, o); return q; }
char *strdup(const char *s) { char *p = malloc(strlen(s) + 1); return strcpy(p, s); }
int abs(int x) { return x < 0 ? -x : x; }
int atoi(const char *s) { int n = 0, g = 0; while (isspace(*s)) s++; if (*s == '-') { g = 1; s++; } else if (*s == '+') s++; while (isdigit(*s)) n = n * 10 + *s++ - '0'; return g ? -n : n; }
void exit(int c) { printf("\nexit %d\n", c); port_halt(); for (;;); }
int system(const char *s) { return -1; }
/* Files live in RAM, so saved games last until the program ends. */
struct FILE { char name[64]; unsigned char *buf; uint32_t len, cap, pos; int used, con; };
static struct FILE con_ = { .con = 1 }, fs[10], wadf;
FILE *stdout = &con_, *stderr = &con_, *stdin = &con_;
static FILE *find(const char *n) { int i; for (i = 0; i < 10; i++) if (fs[i].used && !strcmp(fs[i].name, n)) return &fs[i]; return 0; }
FILE *fopen(const char *n, const char *m) {
    int i; FILE *f;
    if (*m == 'r') {
        if (!strcmp(n, "doom1.wad")) { wadf.buf = port_wad; wadf.len = port_wad_size; wadf.pos = 0; return &wadf; }
        f = find(n); if (f) f->pos = 0; else errno = ENOENT; return f;
    }
    f = find(n); for (i = 0; !f && i < 10; i++) if (!fs[i].used) f = &fs[i];
    if (!f || strlen(n) > 63) return 0;
    f->used = 1; strcpy(f->name, n); f->len = f->pos = 0; return f;
}
int fclose(FILE *f) { return 0; }
size_t fread(void *p, size_t s, size_t n, FILE *f) { uint32_t t = s * n; if (f->con) return 0; if (t > f->len - f->pos) t = f->len - f->pos; memcpy(p, f->buf + f->pos, t); f->pos += t; return s == 1 ? t : t / s; }
size_t fwrite(const void *p, size_t s, size_t n, FILE *f) {
    uint32_t t = s * n; const char *c = p;
    if (f->con) { while (t--) port_out(*c++); return n; }
    if (f->pos + t > f->cap) { uint32_t k = (f->pos + t) * 2 + 4096; void *b = realloc(f->buf, k); if (!b) return 0; f->buf = b; f->cap = k; }
    memcpy(f->buf + f->pos, p, t); f->pos += t; if (f->pos > f->len) f->len = f->pos; return n;
}
int fseek(FILE *f, long o, int w) { f->pos = w == SEEK_SET ? o : w == SEEK_CUR ? f->pos + o : f->len + o; return 0; }
long ftell(FILE *f) { return f->pos; }
int fflush(FILE *f) { return 0; }
int remove(const char *n) { FILE *f = find(n); if (!f) return -1; f->used = 0; return 0; }
int rename(const char *a, const char *b) { FILE *f = find(a); if (!f) return -1; remove(b); strcpy(f->name, b); return 0; }
int mkdir(const char *n, int m) { return 0; }
int putchar(int c) { port_out(c); return c; }
int puts(const char *s) { while (*s) port_out(*s++); port_out('\n'); return 0; }
/* printf with the conversions that Doom uses. */
int vsnprintf(char *o, size_t cap, const char *f, va_list ap) {
    size_t n = 0;
#define PUT(c) do { if (n + 1 < cap) o[n] = (c); n++; } while (0)
    for (; *f; f++) {
        if (*f != '%') { PUT(*f); continue; }
        int left = 0, zero = 0, w = 0, pr = -1, neg = 0, len; char tmp[16]; const char *s;
        for (f++; *f == '-' || *f == '0' || *f == '+' || *f == ' '; f++) { if (*f == '-') left = 1; if (*f == '0') zero = 1; }
        if (*f == '*') { w = va_arg(ap, int); f++; } else while (isdigit(*f)) w = w * 10 + *f++ - '0';
        if (*f == '.') { pr = 0; f++; if (*f == '*') { pr = va_arg(ap, int); f++; } else while (isdigit(*f)) pr = pr * 10 + *f++ - '0'; }
        while (*f == 'l' || *f == 'h' || *f == 'z') f++;
        if (*f == 's') { s = va_arg(ap, char *); if (!s) s = "(null)"; len = 0; while (s[len] && (pr < 0 || len < pr)) len++; zero = 0; }
        else if (*f == 'c') { tmp[0] = va_arg(ap, int); s = tmp; len = 1; }
        else if (*f == '%') { s = "%"; len = 1; }
        else if (*f == 'd' || *f == 'i' || *f == 'u' || *f == 'x' || *f == 'X' || *f == 'p') {
            uint32_t v = va_arg(ap, uint32_t), b = (*f == 'x' || *f == 'X' || *f == 'p') ? 16 : 10; char *e = tmp + 16;
            if ((*f == 'd' || *f == 'i') && (int32_t)v < 0) { neg = 1; v = -v; }
            do { uint32_t d = b == 16 ? v & 15 : v % 10; *--e = d < 10 ? '0' + d : (*f == 'X' ? 'A' : 'a') + d - 10; v = b == 16 ? v >> 4 : v / 10; } while (v);
            s = e; len = tmp + 16 - e;
            if (pr > len) { zero = 1; if (w < pr + neg) w = pr + neg; }
        } else { s = "?"; len = 1; }
        w -= len + neg;
        if (!left && !zero) while (w-- > 0) PUT(' ');
        if (neg) PUT('-');
        if (!left && zero) while (w-- > 0) PUT('0');
        while (len--) PUT(*s++);
        while (left && w-- > 0) PUT(' ');
    }
    if (cap) o[n < cap ? n : cap - 1] = 0;
    return n;
}
int snprintf(char *o, size_t c, const char *f, ...) { va_list a; va_start(a, f); int r = vsnprintf(o, c, f, a); va_end(a); return r; }
int sprintf(char *o, const char *f, ...) { va_list a; va_start(a, f); int r = vsnprintf(o, 1 << 20, f, a); va_end(a); return r; }
int vfprintf(FILE *h, const char *f, va_list a) { char b[512]; int r = vsnprintf(b, sizeof b, f, a); fwrite(b, 1, strlen(b), h); return r; }
int fprintf(FILE *h, const char *f, ...) { va_list a; va_start(a, f); int r = vfprintf(h, f, a); va_end(a); return r; }
int printf(const char *f, ...) { va_list a; va_start(a, f); int r = vfprintf(stdout, f, a); va_end(a); return r; }
int sscanf(const char *s, const char *f, ...) { return 0; }
