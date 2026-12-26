/* The reference build: the same engine and platform layer on the host CPU. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
unsigned char *port_wad; unsigned int port_wad_size;
void port_out(int c) { putchar(c); }
void port_out4(uint32_t w) { fwrite(&w, 4, 1, stdout); }
void port_flush(void) { fflush(stdout); }
int port_in(void) { int c = getchar(); if (c == EOF) exit(0); return c; }
void doomgeneric_Create(int, char **); void doomgeneric_Tick(void);
int main(int argc, char **argv) {
    FILE *f = fopen(getenv("WAD"), "rb"); fseek(f, 0, SEEK_END); port_wad_size = ftell(f); rewind(f);
    port_wad = malloc(port_wad_size); fread(port_wad, 1, port_wad_size, f); fclose(f);
    doomgeneric_Create(argc, argv); for (;;) doomgeneric_Tick();
}
