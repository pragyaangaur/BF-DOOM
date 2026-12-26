/* An ordinary Brainfuck interpreter, for checking. It merges runs and handles
   simple copy loops, and it shares nothing with the compiler. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
typedef struct { int op, a, b; } I;   /* + > [ ] . , and M (add a*cell to cell+b), Z (clear) */
int main(int c, char **v) {
    FILE *f = fopen(v[1], "r"); I *p = 0; int n = 0, cap = 0, sp = 0; static int st[100000]; int ch;
    while ((ch = getc(f)) != EOF) {
        if (!strchr("+-<>[].,", ch) || !ch) continue;
        if (n + 300 > cap) p = realloc(p, (cap = cap * 2 + 4096) * sizeof *p);
        int k = ch == '-' ? '+' : ch == '<' ? '>' : ch, d = ch == '-' || ch == '<' ? -1 : 1;
        if ((k == '+' || k == '>') && n && p[n - 1].op == k) { p[n - 1].a += d; continue; }
        if (k == '[') st[sp++] = n;
        p[n++] = (I){k, d, 0};
        if (k == ']') {
            int s = st[--sp], off = 0, dec = 0, ok = 1, m = 0; I t[256];
            for (int i = s + 1; i < n - 1 && ok; i++) {
                if (p[i].op == '>') off += p[i].a;
                else if (p[i].op == '+') { if (off) { if (m < 250) t[m++] = (I){'M', p[i].a, off}; else ok = 0; } else dec += p[i].a; }
                else ok = 0;
            }
            if (ok && !off && dec == -1) { n = s; for (int i = 0; i < m; i++) p[n++] = t[i]; p[n++] = (I){'Z', 0, 0}; }
            else p[s].a = n - 1, p[n - 1].a = s;
        }
    }
    unsigned char *t = mmap(0, 1L << 30, 3, MAP_ANON | MAP_PRIVATE, -1, 0); unsigned long long steps = 0;
    for (int i = 0; i < n; i++) { steps++; switch (p[i].op) {
        case '+': *t += p[i].a; break; case '>': t += p[i].a; break; case 'M': t[p[i].b] += p[i].a * *t; break; case 'Z': *t = 0; break;
        case '[': if (!*t) i = p[i].a; break; case ']': if (*t) i = p[i].a; break; case '.': putchar(*t); break;
        case ',': fflush(stdout); if ((ch = getchar()) == EOF) goto end; *t = ch; } }
end: fflush(stdout); fprintf(stderr, "%llu interpreter steps\n", steps);
}
