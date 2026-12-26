/* A WAD reader that hands the engine a pointer into memory. */
#include <string.h>
#include "doomtype.h"
#include "w_file.h"
#include "z_zone.h"
extern unsigned char *port_wad; extern unsigned int port_wad_size;
extern wad_file_class_t stdc_wad_file;
static wad_file_t *Open(char *path) {
    wad_file_t *w = Z_Malloc(sizeof *w, PU_STATIC, 0);
    w->file_class = &stdc_wad_file; w->mapped = port_wad; w->length = port_wad_size;
    return w;
}
static void Close(wad_file_t *w) { Z_Free(w); }
static size_t Read(wad_file_t *w, unsigned int off, void *buf, size_t n) {
    if (off >= port_wad_size) return 0;
    if (n > port_wad_size - off) n = port_wad_size - off;
    memcpy(buf, port_wad + off, n); return n;
}
wad_file_class_t stdc_wad_file = { Open, Close, Read };
