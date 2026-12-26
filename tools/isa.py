"""The byte-coded instruction set shared by the image builder and the CPU generator.

An instruction is 8 bytes: op, rd*4, rs1*4, rs2*4, i0, i1, i2, i3. Register r
is guest memory at address 4*r, and slot 32 takes results that nobody reads."""
OPS = """ADD LW BNE SW BEQ SLL0 SRL1 JAL LBU JR AND SUB SRA2 BLT BGE SB LHU SLL2 BLTU BGEU OR SRL2 SRA1
SLL1 SRL3 SRL4 LH XOR MUL SRA3 SRA4 SLL3 SH LB SLTU SLT MULH MULHU MULHSU SLL SRL SRA JALR OUT4 OUT IN HALT""".split()
NUM = {n: i for i, n in enumerate(OPS)}
