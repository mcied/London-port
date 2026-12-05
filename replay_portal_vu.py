"""VU0 macro instructions used by the US EE portal and camera matrix replays.

Runs the finite normal inputs in the replay using binary32 register writes.
Pipeline latency, exceptional arithmetic and unused flags are outside its scope.
"""
import math
import struct

from unicorn import mips_const as reg


def single(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


class PortalVU:
    def __init__(self):
        self.vf = [[0.0] * 4 for _ in range(32)]
        self.vf[0][3] = 1.0
        self.acc = [0.0] * 4
        self.q = 0.0
        self.sign = 0

    def execute(self, cpu, ins):
        opcode = ins >> 26
        rs, ft, fs, fd = (ins >> 21) & 31, (ins >> 16) & 31, (ins >> 11) & 31, (ins >> 6) & 31
        if opcode in (0x36, 0x3E):  # lqc2 / sqc2
            displacement = (ins & 0x7FFF) - (ins & 0x8000)
            address = cpu.reg_read(reg.UC_MIPS_REG_0 + rs) + displacement
            assert address % 16 == 0
            if opcode == 0x36:
                assert ft != 0
                self.vf[ft][:] = struct.unpack("<4f", cpu.mem_read(address, 16))
            else:
                cpu.mem_write(address, struct.pack("<4f", *self.vf[ft]))
            return
        assert opcode == 0x12
        if rs == 2:  # cfc2 rt, MAC
            assert fs == 17
            cpu.reg_write(reg.UC_MIPS_REG_0 + ft, self.sign)
            return
        assert rs & 16
        op, mask = ins & 63, rs & 15
        a, b = self.vf[fs], self.vf[ft]
        if (op, fd) == (0x3E, 14):  # vrsqrt Q, fs.component, ft.component
            self.q = single(a[mask & 3] / math.sqrt(b[mask >> 2]))
            return
        if (op, fd) in ((0x3F, 14), (0x3F, 11)):  # vwaitq / vnop
            return
        dest = self.vf[fd]
        if op == 0x28:  # vadd
            result = [x + y for x, y in zip(a, b)]
        elif (op, fd) == (0x3D, 12):  # vmr32: rotate lanes left into Ft
            dest = self.vf[ft]
            result = a[1:] + a[:1]
        elif op == 0x2C:
            result = [x - y for x, y in zip(a, b)]
        elif op == 0x2A:
            result = [x * y for x, y in zip(a, b)]
        elif op == 0x1C:
            result = [x * self.q for x in a]
        elif op in (0, 1, 2):
            result = [x + b[op] for x in a]
        elif 0x18 <= op <= 0x1A:
            result = [x * b[op & 3] for x in a]
        elif (op, fd) == (0x3E, 11):  # vopmula
            dest = self.acc
            result = [a[1]*b[2], a[2]*b[0], a[0]*b[1], 0]
        elif op == 0x2E:  # vopmsub
            result = [self.acc[i] - a[(i + 1) % 3]*b[(i + 2) % 3] for i in range(3)] + [0]
        elif (op, fd) == (0x3C, 6):  # vmulax
            dest = self.acc
            result = [x*b[0] for x in a]
        elif fd == 2 and op in (0x3D, 0x3E):  # vmadday, vmaddaz
            dest = self.acc
            result = [v + x*b[op & 3] for v, x in zip(self.acc, a)]
        elif op in (0x0A, 0x0B):  # vmaddz, vmaddw
            result = [v + x*b[op & 3] for v, x in zip(self.acc, a)]
        else:
            raise ValueError(f"Unexpected VU instruction {ins:#010x}")
        for lane, value in enumerate(result):
            bit = 8 >> lane
            if mask & bit:
                value = single(value)
                if dest is not self.vf[0]:
                    dest[lane] = value
                if (op, fd) == (0x3D, 12):  # vmr32 leaves MAC flags unchanged
                    continue
                self.sign = (self.sign & ~(bit << 4)) | ((bit << 4) if math.copysign(1, value) < 0 else 0)
