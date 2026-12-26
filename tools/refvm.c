/* Reference model of the CPU in C. The Brainfuck CPU must match it. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include "ops.h"
static uint8_t M[(1 << 24) + 65536];
static uint64_t cnt[256], pair[256][256];
#define R(i) (*(uint32_t *)(M + (i)))
static void prof(uint64_t n) {
    fprintf(stderr, "instructions %llu\n", n);
    if (!getenv("PROF")) return;
    for (int i = 0; i < NOPS; i++) fprintf(stderr, "%6.2f%% %s\n", 100.0 * cnt[i] / n, opname[i]);
    for (int k = 0; k < 40; k++) { int x = 0, y = 0; for (int i = 0; i < NOPS; i++) for (int j = 0; j < NOPS; j++) if (pair[i][j] > pair[x][y]) x = i, y = j;
        fprintf(stderr, "%6.2f%% %s %s\n", 100.0 * pair[x][y] / n, opname[x], opname[y]); pair[x][y] = 0; }
}
int main(int argc, char **argv) {
    FILE *f = fopen(argv[1], "rb"); int n, c, fr = 0; uint64_t ic = 0, last = 0; int pv = 0, P = getenv("PROF") != 0;
    while ((n = getc(f)) > 0) { uint32_t a = getc(f); a |= getc(f) << 8; a |= getc(f) << 16; fread(M + a, 1, n, f); }
    uint32_t pc = 0x1000;
    for (;;) {
        uint8_t *i = M + 2 * pc; uint32_t A = R(i[2]), B = R(i[3]), I = *(uint32_t *)(i + 4), r = 0; uint32_t V = B + I;
        uint32_t ad = (A & 0xffffff) + i[4] + 256 * i[5] - i[6] - 256 * i[7]; uint8_t *m = M + ad; uint32_t npc = pc + 4; int op = i[0];
        ic++; if (P) { cnt[op]++; pair[pv][op]++; pv = op; }
        #define SH(k) (((uint64_t)A * i[4]) >> (8 * k))
        #define SA(k) (((int64_t)(int32_t)A * i[4]) >> (8 * k))
        switch (op) {
        case ADD: r = A + V; break; case SUB: r = A - V; break; case AND: r = A & V; break; case OR: r = A | V; break; case XOR: r = A ^ V; break;
        case SLT: r = (int32_t)A < (int32_t)V; break; case SLTU: r = A < V; break;
        case MUL: r = A * B; break; case MULH: r = (int64_t)(int32_t)A * (int32_t)B >> 32; break; case MULHSU: r = (int64_t)(int32_t)A * (uint64_t)B >> 32; break; case MULHU: r = (uint64_t)A * B >> 32; break;
        case SLL0: r = A * i[4]; break; case SLL1: r = A * i[4] << 8; break; case SLL2: r = A * i[4] << 16; break; case SLL3: r = A * i[4] << 24; break;
        case SRL1: r = SH(1); break; case SRL2: r = SH(2); break; case SRL3: r = SH(3); break; case SRL4: r = SH(4); break;
        case SRA1: r = SA(1); break; case SRA2: r = SA(2); break; case SRA3: r = SA(3); break; case SRA4: r = SA(4); break;
        case SLL: r = A << (B & 31); break; case SRL: r = A >> (B & 31); break; case SRA: r = (int32_t)A >> (B & 31); break;
        case LW: r = *(uint32_t *)m; break; case LHU: r = *(uint16_t *)m; break; case LH: r = *(int16_t *)m; break; case LBU: r = *m; break; case LB: r = *(int8_t *)m; break;
        case SW: *(uint32_t *)m = B; break; case SH: *(uint16_t *)m = B; break; case SB: *m = B; break;
        case BEQ: if (A == B) npc = I; break; case BNE: if (A != B) npc = I; break; case BLT: if ((int32_t)A < (int32_t)B) npc = I; break; case BGE: if ((int32_t)A >= (int32_t)B) npc = I; break;
        case BLTU: if (A < B) npc = I; break; case BGEU: if (A >= B) npc = I; break;
        case JAL: r = npc; npc = I; break; case JR: r = npc; npc = A & 0xffffff; break; case JALR: r = npc; npc = (A + I) & 0xffffff; break;
        case OUT: putchar(A & 255); break; case OUT4: fwrite(&A, 4, 1, stdout); break;
        case IN: fflush(stdout); if (getenv("TICK")) { fprintf(stderr, "in at %llu (+%llu)\n", ic, ic - last); last = ic; }
            c = getchar(); if (c == EOF) { prof(ic); return 0; } r = c; break;
        case HALT: fflush(stdout); prof(ic); return 0;
        default: fprintf(stderr, "bad op %d at %x\n", op, pc); return 1;
        }
        R(i[1]) = r; pc = npc;
    }
}
