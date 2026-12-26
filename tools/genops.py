"""Write the opcode enum for the reference VM."""
from isa import OPS
print('enum{' + ','.join(OPS) + '};\n#define NOPS %d\nstatic const char*opname[]={' % len(OPS) + ','.join('"%s"' % o for o in OPS) + '};')
