"""Bounded PFS.IRX request and worker replay for the SCUS-97133 disc."""
import hashlib
import struct

from unicorn import Uc, UC_ARCH_MIPS, UC_HOOK_CODE, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN
from unicorn import mips_const as reg


class PfsWorker:
    def __init__(self, iso, ee, pack_sector):
        self.iso = iso
        self.ee = ee
        self.cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
        self.cpu.mem_map(0, 0x200000)
        with iso.open("rb") as disc:
            disc.seek(2191293 * 2048)
            module = disc.read(45654)
        assert hashlib.sha256(module).hexdigest() == "d5d6862c04dfa11a331da1c215fd4036b4efadcb01723e28c8f77903a2da9932"
        section_table = struct.unpack_from("<I", module, 32)[0]
        entry_size, count = struct.unpack_from("<HH", module, 46)
        for index in range(count):
            _, kind, flags, addr, offset, size = struct.unpack_from("<6I", module, section_table + index * entry_size)
            if kind == 1 and flags & 2 and size:
                self.cpu.mem_write(addr, module[offset:offset + size])
        self.write(0x4964, 1)  # CD source
        self.write(0x4968, 1)  # packed archive
        self.write(0x4970, pack_sector)
        self.cpu.reg_write(reg.UC_MIPS_REG_SP, 0x1F0000)
        self.cpu.reg_write(reg.UC_MIPS_REG_GP, 0xC950)
        self.cpu.hook_add(UC_HOOK_CODE, self.kernel)
        self.calls = []
        self.dmas = []
        self.reads = []

    def write(self, address, value):
        self.cpu.mem_write(address, struct.pack("<I", value))

    def word(self, address):
        return int.from_bytes(self.cpu.mem_read(address, 4), "little")

    def kernel(self, cpu, pc, size, _):
        if not 0x4500 <= pc < 0x4800:
            return
        a0, a1, a2 = [cpu.reg_read(r) for r in (reg.UC_MIPS_REG_A0, reg.UC_MIPS_REG_A1, reg.UC_MIPS_REG_A2)]
        result = 0
        if pc == 0x4514:  # sceCdRead
            assert 0 < a1 <= 16 and a2 in (0x49A8, 0xC9A8)
            with self.iso.open("rb") as disc:
                disc.seek(a0 * 2048)
                data = disc.read(a1 * 2048)
            assert len(data) == a1 * 2048
            cpu.mem_write(a2, data)
            self.reads.append((a0, a1))
            result = 1
        elif pc == 0x4684:  # sceSifSetDma
            source, dest, length, attr = struct.unpack("<4I", cpu.mem_read(a0, 16))
            assert a1 == 1 and attr == 0 and 0 < length <= 32768
            self.ee.mem_write(dest, bytes(cpu.mem_read(source, length)))
            self.dmas.append((dest, length))
            result = 1
        elif pc == 0x468C:  # sceSifDmaStat
            result = 0xFFFFFFFF
        elif pc == 0x46D4:  # memcpy import
            cpu.mem_write(a0, bytes(cpu.mem_read(a1, a2)))
            result = a0
        elif pc == 0x4640:  # sceSifCallRpc
            self.calls.append((a1, a2))
        elif pc not in (0x4524, 0x4534, 0x459C, 0x45A4, 0x4604, 0x4650, 0x46B0, 0x476C):
            raise AssertionError(f"unexpected IOP import {pc:#x}")
        cpu.reg_write(reg.UC_MIPS_REG_V0, result)
        cpu.reg_write(reg.UC_MIPS_REG_PC, cpu.reg_read(reg.UC_MIPS_REG_RA))

    def call(self, addr, *args):
        self.cpu.reg_write(reg.UC_MIPS_REG_RA, 0x1FF000)
        for r, v in zip((reg.UC_MIPS_REG_A0, reg.UC_MIPS_REG_A1, reg.UC_MIPS_REG_A2), args):
            self.cpu.reg_write(r, v)
        self.cpu.emu_start(addr, 0x1FF000, count=50000)
        assert self.cpu.reg_read(reg.UC_MIPS_REG_PC) == 0x1FF000

    def enqueue(self, descriptor):
        message = bytes(self.ee.mem_read(descriptor, 0x70))
        self.cpu.mem_write(0x17200, message)
        self.call(0x2904, 0, 0x17200, len(message))

    def deliver(self, descriptor, reply):
        self.calls.clear()
        self.dmas.clear()
        self.enqueue(descriptor)
        assert not self.calls and not self.dmas
        self.complete(descriptor, reply)

    def complete(self, descriptor, reply):
        message = bytes(self.ee.mem_read(descriptor, 0x70))
        dest_reply, sector, size, dest = struct.unpack_from("<4I", message, 0x60)
        assert dest_reply == reply, (hex(dest_reply), hex(reply))
        self.calls.clear()
        self.dmas.clear()
        self.reads.clear()
        for _ in range((size + 32767) // 32768 + 1):
            self.call(0x14E8)
        assert self.calls == [(0, 1)]
        assert self.reads == [(self.word(0x4970) + sector + offset // 2048, (min(32768, size - offset) + 2047) // 2048) for offset in range(0, size, 32768)]
        assert self.dmas[:-1] == [(dest + offset, min(32768, size - offset) & ~63) for offset in range(0, size, 32768)]
        tail = size % 64
        expected_reply_dma = (reply, 128) if tail else (reply + 64, 64)
        assert self.dmas[-1] == expected_reply_dma
        assert struct.unpack("<II", self.ee.mem_read(reply + 0x40, 8)) == (tail, 0)
        print(f"PFS worker: {len(self.reads)} CD reads, {len(self.dmas)} DMA submissions, {tail} reply-tail bytes")
