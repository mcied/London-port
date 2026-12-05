"""Bounded SCUS-97133 residency replay. Requires unicorn 2.1; see WORK_STATUS.md."""

import argparse
import hashlib
import json
import struct
from pathlib import Path

from unicorn import (
    Uc,
    UC_ARCH_MIPS,
    UC_MODE_MIPS64,
    UC_MODE_LITTLE_ENDIAN,
    UC_HOOK_CODE,
)
from unicorn import mips_const as reg

GLOBAL, TABLE, ARRAY = 0x38A9B4, 0x810000, 0x820000
SLOT, BUFFER, OBJECT = 0x3A44D8, 0xA00000, 0xB30000
STACK, RETURN = 0xD01000, 0xD02000
PACK = 1904394240


def replay(iso, inputs):
    manifest = json.loads(Path(__file__).with_name("streaming_inputs.json").read_text())
    blobs = {}
    for item in manifest["inputs"]:
        data = (inputs / item["file"]).read_bytes()
        assert (
            len(data) == item["size"]
            and hashlib.sha256(data).hexdigest() == item["sha256"]
        )
        blobs[item["file"]] = data

    with iso.open("rb") as disc:
        disc.seek(PACK)
        header = disc.read(0x40000)
        count = struct.unpack_from("<I", header, 0x190)[0]
        groups = 0x198
        records = groups + count * 0x74
        (group,) = [
            p
            for p in range(groups, records, 0x74)
            if header[p : p + 12] == b"big\0bigfiles"
        ]
        first, last, offset = struct.unpack_from("<III", header, group + 0x68)
        size, sector, _ = struct.unpack_from("<III", header, records + offset)
        assert (
            first == 1
            and last >= first
            and PACK + sector * 2048 == manifest["inputs"][2]["offset"]
        )
        disc.seek(PACK + sector * 2048)
        transfer = disc.read(size)
    c360, c361 = blobs["cell_360.bin"], blobs["cell_361.bin"]
    assert transfer.startswith(c361 + c360)
    vertices = lambda b, p: [b[i : i + 16] for i in range(p, p + 64, 16)]
    assert struct.unpack_from("<II", c360, 0x60) == (4, 361)
    assert struct.unpack_from("<II", c361, 0x10) == (4, 360)
    assert vertices(c360, 0x70) == vertices(c361, 0x20)[::-1]

    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS64 | UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0x100000, 0xD00000)
    cpu.mem_write(0x100000, blobs["SCUS_971.33"][0x1000 : 0x1000 + 0x2D9464])

    def get(name):
        return cpu.reg_read(getattr(reg, "UC_MIPS_REG_" + name.upper()))

    def put(**args):
        for name, value in args.items():
            cpu.reg_write(getattr(reg, "UC_MIPS_REG_" + name.upper()), value)

    def word(p):
        return int.from_bytes(cpu.mem_read(p, 4), "little")

    def write(p, value):
        cpu.mem_write(p, struct.pack("<I", value))

    def string(p):
        return bytes(cpu.mem_read(p, 128)).split(b"\0", 1)[0]

    stop = None

    def run(start, end, **args):
        nonlocal stop
        stop = end
        put(**args)
        cpu.emu_start(start, 0, count=50000)
        assert get("pc") == end, (hex(start), hex(get("pc")), hex(end))

    def call(start, **args):
        run(start, RETURN, ra=RETURN, **args)

    request = {}
    visited = set()

    def hook(uc, pc, _size, _):
        if pc == stop:
            uc.emu_stop()
            return
        visited.add(pc)
        code = word(pc)
        op = code >> 26
        # EE quadword saves/restores: only low 32-bit scalar register lanes are live here.
        if op in (0x1E, 0x1F):
            index = reg.UC_MIPS_REG_0 + ((code >> 16) & 31)
            address = (
                uc.reg_read(reg.UC_MIPS_REG_0 + ((code >> 21) & 31))
                + struct.unpack("<h", struct.pack("<H", code & 65535))[0]
            )
            if op == 0x1F:
                write(address, uc.reg_read(index))
            else:
                uc.reg_write(index, word(address))
            put(pc=pc + 4)
        elif pc == 0x26E100:  # EE mult s1,s0,v0 also writes rd
            put(s1=get("s0") * get("v0"), pc=pc + 4)
        elif pc == 0x312688:
            assert string(get("a1")) == b"bigfiles\\%d.big"
            path = string(get("a1")) % get("a2")
            uc.mem_write(get("a0"), path + b"\0")
            put(v0=len(path), pc=get("ra"))
        elif pc == 0x2A69C8:  # async request accepted; no transfer yet
            request.update(
                path=string(get("a0")).decode(),
                buffer=get("a1"),
                limit=get("a2"),
                callback=get("a3"),
                user=get("t0"),
            )
            put(v0=1, pc=get("ra"))
        elif pc == 0x29DED8:
            assert get("a0") == 512 * 4
            put(v0=ARRAY, pc=get("ra"))
        elif pc == 0x205308:  # authored allocator backing
            put(v0=OBJECT, pc=get("ra"))
        elif pc == 0x312AD8:  # equality is all this caller uses
            put(v0=int(string(get("a0")) != string(get("a1"))), pc=get("ra"))
        elif pc == 0x274420 and string(get("s2")) != b"fileEnd":
            # Skip per-chunk rendering, collision and texture construction.
            # Resume the original chunk-size accounting and advance.
            put(pc=0x274B38)
        elif pc in (0x274BA0, 0x2059A0, 0x1C6098):
            put(pc=get("ra"))

    cpu.hook_add(UC_HOOK_CODE, hook)
    put(sp=STACK)
    # Enter after the header allocation. Poison storage to verify the original zero loop.
    write(0x3A44BC, 0x830000)
    write(0x830008, 512 - 0x80)
    cpu.mem_write(ARRAY, bytes([0xFF]) * (512 * 4))
    run(0x26DDF4, 0x26DE40, v0=TABLE, s0=0x3A0000, s2=GLOBAL)
    assert word(GLOBAL) == TABLE and word(TABLE) == 512 and word(TABLE + 4) == ARRAY
    assert bytes(cpu.mem_read(ARRAY, 512 * 4)) == bytes(512 * 4)
    write(
        ARRAY + 4 * 360, 0xB40100
    )  # neighboring cell already resident in this control
    write(0x3A44B4, BUFFER)

    def observe(label):
        call(0x206688, a0=361)
        resident = get("v0")
        assert word(ARRAY + 360 * 4) == 0xB40100
        print(
            f"{label}: request_state={word(SLOT + 4)} slot361=0x{word(ARRAY + 361 * 4):08x} lookup361=0x{resident:08x}"
        )
        return resident

    assert observe("absent") == 0
    call(0x26E050, a0=first, a1=0)
    assert request == dict(
        path="bigfiles\\1.big",
        buffer=BUFFER,
        limit=0x80000,
        callback=0x26DEB8,
        user=SLOT,
    )
    assert word(SLOT + 4) == 4 and observe("request accepted") == 0
    cpu.mem_write(BUFFER, transfer)
    # Device completion and its two arguments are supplied, not a PS2 device simulation.
    run(request["callback"], 0x26DED8, a0=BUFFER, a1=size, a2=SLOT)
    assert word(SLOT + 4) == 5 and observe("completion callback") == 0
    run(0x2701E8, 0x27032C, s1=SLOT, s6=1)
    assert word(SLOT + 4) == 6 and observe("pending parse") == 0
    # Stop upon entering post-publication helper, after the JAL delay-slot store.
    run(0x2701E8, 0x1F64D0, s1=SLOT, s6=1)
    assert word(OBJECT) == 361 and word(SLOT + 0x14) == BUFFER + len(c361)
    assert observe("published") == OBJECT
    run(0x2704E0, 0x270504, v1=0x390000, s0=OBJECT)
    assert observe("retirement store") == 0
    assert {
        0x26E128,
        0x26E170,
        0x26DEC4,
        0x270218,
        0x274400,
        0x274A98,
        0x2702A8,
        0x270500,
    } <= visited
    print(
        f"requested {request['path']}; supplied {size} bytes from sector {sector} relative to PACK_EE.PAK"
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("iso", type=Path)
    ap.add_argument("inputs", type=Path)
    args = ap.parse_args()
    replay(args.iso, args.inputs)
