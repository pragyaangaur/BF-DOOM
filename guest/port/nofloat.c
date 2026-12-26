int puts(const char *); void port_halt(void);
/* Floating point appears only in the mouse and benchmark code, which this
   port never reaches. Stop loudly if that is ever wrong. */
#define NOFP(n) int n(void) { puts("\nfloat: " #n); port_halt(); for (;;); }
NOFP(__floatsisf) NOFP(__mulsf3) NOFP(__addsf3) NOFP(__fixsfsi) NOFP(__ltdf2) NOFP(__extendsfdf2) NOFP(__divsf3) NOFP(__truncdfsf2) NOFP(fabs) NOFP(atof)
