"""Bounded SCUS-97133 residency replay. Requires unicorn 2.1; see WORK_STATUS.md."""

import argparse
import hashlib
import json
import math
import struct
from pathlib import Path

from unicorn import (
    Uc,
    UC_ARCH_MIPS,
    UC_MODE_MIPS64,
    UC_MODE_LITTLE_ENDIAN,
    UC_HOOK_CODE,
    UC_HOOK_MEM_WRITE,
)
from unicorn import mips_const as reg

GLOBAL, TABLE, ARRAY = 0x38A9B4, 0x810000, 0x820000
SLOT, BUFFER, OBJECT = 0x3A44D8, 0xA00000, 0xB30000
STACK, RETURN = 0xD01000, 0xD02000
PACK = 1904394240


def replay(iso, inputs, retry_control=False, cold_pair=False, pfs_iop=False, full_group=False, scene=False, mission_ready=None):
    cold_pair = cold_pair or full_group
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
        header = disc.read(0x50000)
        count = struct.unpack_from("<I", header, 0x190)[0]
        groups = 0x198
        records = groups + count * 0x74
        (group,) = [
            p
            for p in range(groups, records, 0x74)
            if header[p : p + 12] == b"big\0bigfiles"
        ]
        first, last, offset = struct.unpack_from("<III", header, group + 0x68)
        group_directory = records + offset
        size, sector, checksum = struct.unpack_from("<III", header, group_directory)
        assert (
            first == 1
            and last >= first
            and PACK + sector * 2048 == manifest["inputs"][2]["offset"]
        )
        disc.seek(PACK + sector * 2048)
        transfer = disc.read(size)
        # Named-file directory leaf for bigfiles/groups.dat (SCUS-97133).
        leaf = 0x41DFA
        assert header[leaf + 15 : leaf + 22] == b"groups\x09"
        gs = int.from_bytes(header[leaf : leaf + 3], "little")
        length, group_check = struct.unpack_from("<II", header, leaf + 7)
        disc.seek(PACK + gs * 2048)
        metadata = disc.read(length)
        from functools import reduce
        from operator import xor

        assert (
            reduce(xor, (x for (x,) in struct.iter_unpack("<I", metadata)), length)
            == group_check
        )
        assert metadata[:4] == b"BIG\0"
    c360, c361 = blobs["cell_360.bin"], blobs["cell_361.bin"]
    assert transfer.startswith(c361 + c360)
    resident_capacity = struct.unpack_from("<I", metadata, 8)[0] + 0x80
    vertices = lambda b, p: [b[i : i + 16] for i in range(p, p + 64, 16)]
    assert struct.unpack_from("<II", c360, 0x60) == (4, 361)
    assert struct.unpack_from("<II", c361, 0x10) == (4, 360)
    assert vertices(c360, 0x70) == vertices(c361, 0x20)[::-1]

    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS64 | UC_MODE_LITTLE_ENDIAN)
    cpu.ctl_set_cpu_model(reg.UC_CPU_MIPS64_MIPS64R2_GENERIC)
    cpu.mem_map(0x100000, 0xD00000)
    cpu.mem_map(0x70000000, 0x4000)  # EE scratchpad used by cell retirement
    cpu.mem_write(0x100000, blobs["SCUS_971.33"][0x1000 : 0x1000 + 0x2D9464])

    # Lower R5900 LQ/SQ stack spills to LD/SD on this scalar path. Native execution
    # preserves branch delay semantics, including a restore in a taken branch.
    elf = blobs["SCUS_971.33"]
    section_header = struct.unpack_from("<I", elf, 0x20)[0]
    text_offset, text_size = struct.unpack_from("<II", elf, section_header + 40 + 16)
    text = bytearray(elf[text_offset : text_offset + text_size])
    from replay_portal_vu import PortalVU
    portal_vu = PortalVU()
    portal_ops = {}
    stack_wide = {}
    wide_ops = {}
    high_lanes = [0] * 32
    for pos in range(0, len(text) - 3, 4):
        ins = struct.unpack_from("<I", text, pos)[0]
        opcode = ins >> 26
        pc = 0x100000 + pos
        if scene and (0x102190 <= pc <= 0x102228 or 0x110EC0 <= pc <= 0x110EDC or
                      0x1110C8 <= pc <= 0x1110E8 or 0x1016CC <= pc <= 0x1016EC or 0x120B28 <= pc <= 0x120B68 or
                      0x30D658 <= pc <= 0x30D6C8 or 0x30D770 <= pc <= 0x30D794 or
                      0x206394 <= pc <= 0x2063F0 or 0x1CB4B8 <= pc <= 0x1CB584) and opcode in (0x12, 0x36, 0x3E):
            portal_ops[pc] = ins
            struct.pack_into("<I", text, pos, 0)
            continue
        if scene and pc == 0x311AC4:  # PCPYH v1,t0 in the native short memset.
            assert ins == 0x70081EE9
            wide_ops[pc] = ins
            struct.pack_into("<I", text, pos, 0)
            continue
        is_unpack = opcode == 0x1C and (ins & 63) == 8 and ((ins >> 6) & 31) in (0x12, 0x16)
        if scene and ((opcode in (0x1E, 0x1F) and ((ins >> 21) & 31) != 29) or is_unpack):
            wide_ops[0x100000 + pos] = ins
            struct.pack_into("<I", text, pos, 0)
        elif opcode in (0x1E, 0x1F) and (ins >> 21) & 31 == 29:
            if scene:
                stack_wide[0x100000 + pos] = ins
            struct.pack_into(
                "<I",
                text,
                pos,
                (ins & 0x3FFFFFF) | ((0x37 if opcode == 0x1E else 0x3F) << 26),
            )
        elif ins & 0xFC0007FF == 0x18 and (ins >> 11) & 31:
            # The executed paths consume rd (32-bit index products) only.
            struct.pack_into("<I", text, pos, 0x70000002 | (ins & 0x03FFF800))
    # The EE truncates these finite, in-range values. Generic MIPS CVT.W.S
    # obeys FCSR, so use TRUNC.W.S with the original source and destination.
    for pc, original in (
        (0x13973C, 0x46000824),  # camera motion sample
        (0x16EB78, 0x46000064),  # vehicle handler timer
        (0x1B265C, 0x460000A4),  # waypoint source cell
        (0x266FE8, 0x46000824),  # vehicle impact sound and math helpers
        (0x30A608, 0x46006024),
        (0x30B0B4, 0x46006024),
        (0x26E200, 0x46000064),  # bearing in 4096 units per turn
        (0x26F328, 0x46000064),  # camera heading
        (0x26F6CC, 0x46000064),  # distance to a streaming candidate
        (0x27136C, 0x460000E4),  # camera X, Y and Z
        (0x271378, 0x46000824),
        (0x271380, 0x46001024),
        (0x274778, 0x46000064),  # cell parser
        (0x274794, 0x46000064),
        (0x2747D4, 0x460000A4),
        (0x2747DC, 0x46000824),
        (0x27A284, 0x46000064),  # cutscene keyframe lookup time
    ):
        offset = pc - 0x100000
        assert struct.unpack_from("<I", text, offset)[0] == original
        struct.pack_into("<I", text, offset, (original & ~0x3F) | 0x0D)
    # EE SQRT.S reads Ft. At the replayed normalization RSQRT.S sites Fs is
    # the constant 1 and Ft is the nonzero squared length. For these
    # finite, nonnegative operands generic unary operations use Fs.
    for pc, original, unary in ((0x137874, 0x46040016, 0x46002016),
                                (0x1378A8, 0x460D0344, 0x46006B44),
                                (0x1C869C, 0x46030016, 0x46001816),
                                (0x1693D8, 0x4603A816, 0x46001816),
                                (0x1694C4, 0x4603A816, 0x46001816),
                                (0x1695FC, 0x4603A816, 0x46001816),
                                (0x169DA0, 0x46034016, 0x46001816),
                                (0x1696E0, 0x46030016, 0x46001816),
                                (0x16978C, 0x46030016, 0x46001816),
                                (0x169808, 0x46030016, 0x46001816),
                                (0x1698D4, 0x4603B016, 0x46001816),
                                (0x1699C4, 0x4603B016, 0x46001816),
                                (0x2580EC, 0x46140504, 0x4600A504),
                                (0x263354, 0x46030584, 0x46001D84),
                                (0x2633BC, 0x46030016, 0x46001816),
                                (0x263414, 0x46030016, 0x46001816),
                                (0x2634B0, 0x46060016, 0x46003016)):
        offset = pc - 0x100000
        assert struct.unpack_from("<I", text, offset)[0] == original
        struct.pack_into("<I", text, offset, unary)
    cpu.mem_write(0x100000, bytes(text))

    def get(name):
        return cpu.reg_read(getattr(reg, "UC_MIPS_REG_" + name.upper()))

    def put(**args):
        for name, value in args.items():
            cpu.reg_write(getattr(reg, "UC_MIPS_REG_" + name.upper()), value)

    def word(p):
        return int.from_bytes(cpu.mem_read(p, 4), "little")

    def write(p, value):
        cpu.mem_write(p, struct.pack("<I", value & 0xFFFFFFFF))

    def string(p):
        return bytes(cpu.mem_read(p, 128)).split(b"\0", 1)[0]

    stop = None

    def run(start, end, **args):
        nonlocal stop
        stop = end
        put(**args)
        cpu.emu_start(start, 0, count=1500000)
        assert get("pc") == end, (hex(start), hex(get("pc")), hex(end))

    def call(start, **args):
        run(start, RETURN, ra=RETURN, **args)

    descriptor, reply, pak_header = 0x880000, 0x884000, 0x890000
    request = {}
    sends = []
    checksum_passes = []
    callbacks = []
    visited = set()
    texture_table = 0x940000
    pool_backing = 0x960000
    pool_limit = BUFFER
    building_camera = False
    active_payload = transfer
    active_buffer = BUFFER
    models = []
    instance_counts = []
    first_cell_model_counts = []
    allocated = []
    publications = []
    transform_copies = 0
    identity = struct.pack("<16f", *(float(i % 5 == 0) for i in range(16)))

    def xyz(addr):
        return struct.unpack("<3f", cpu.mem_read(addr, 12))

    def delta(a, b):
        return tuple(x - y for x, y in zip(a, b))

    def cross(a, b):
        x, y, z = a
        u, v, w = b
        return (y*w - z*v, z*u - x*w, x*v - y*u)

    def dot(a, b):
        return sum(x*y for x, y in zip(a, b))

    def fpr(register):
        bits = cpu.reg_read(register) & 0xFFFFFFFF
        return struct.unpack("<f", struct.pack("<I", bits))[0]

    submitted_fov = None
    rpc_busy = False

    def hook(uc, pc, _size, _):
        nonlocal pool_backing, transform_copies, submitted_fov
        if pc == stop:
            uc.emu_stop()
            return
        visited.add(pc)
        if pc in portal_ops:
            ins = portal_ops[pc]
            if ins >> 26 == 0x12 and (ins >> 21) & 31 == 1:  # QMFC2: copy all four VF lanes to a GPR.
                rt, fs = (ins >> 16) & 31, (ins >> 11) & 31
                low, high = struct.unpack("<QQ", struct.pack("<4f", *portal_vu.vf[fs]))
                if rt:
                    uc.reg_write(reg.UC_MIPS_REG_0 + rt, low)
                    high_lanes[rt] = high
            elif ins == 0x48A20800:  # QMTC2 v0, vf1 at 0x120b58.
                low = uc.reg_read(reg.UC_MIPS_REG_2)
                portal_vu.vf[1][:] = struct.unpack("<4f", struct.pack("<QQ", low, high_lanes[2]))
            elif ins & 0xFC0007FF == 0x4800033C:  # VMOVE selected vector lanes
                ft, fs, mask = (ins >> 16) & 31, (ins >> 11) & 31, (ins >> 21) & 15
                for lane in range(4):
                    if mask & (8 >> lane):
                        portal_vu.vf[ft][lane] = portal_vu.vf[fs][lane]
            else:
                portal_vu.execute(uc, ins)
            return
        if pc in stack_wide:
            # Unicorn handles the lower 64 bits and the branch delay slot.
            ins = stack_wide[pc]
            target = (ins >> 16) & 31
            offset = (ins & 65535) - ((ins & 32768) << 1)
            high_addr = ((get("sp") + offset) & ~15) + 8
            if ins >> 26 == 0x1F:
                uc.mem_write(high_addr, struct.pack("<Q", high_lanes[target]))
            elif target:
                high_lanes[target] = int.from_bytes(uc.mem_read(high_addr, 8), "little")
        if pc in wide_ops:
            ins = wide_ops[pc]
            rs, rt, rd = (ins >> 21) & 31, (ins >> 16) & 31, (ins >> 11) & 31
            lhs = uc.reg_read(reg.UC_MIPS_REG_0 + rs)
            rhs = uc.reg_read(reg.UC_MIPS_REG_0 + rt)
            op = ins >> 26
            if ins == 0x70081EE9:
                repeat_halfword = 0x0001000100010001
                uc.reg_write(reg.UC_MIPS_REG_0 + rd, (rhs & 0xFFFF) * repeat_halfword)
                high_lanes[rd] = (high_lanes[rt] & 0xFFFF) * repeat_halfword
            elif op in (0x1E, 0x1F):
                displacement = (ins & 65535) - ((ins & 32768) << 1)
                addr = (lhs + displacement) & 0xFFFFFFF0
                if op == 0x1E:
                    low, high = struct.unpack("<QQ", uc.mem_read(addr, 16))
                    if rt:
                        uc.reg_write(reg.UC_MIPS_REG_0 + rt, low)
                        high_lanes[rt] = high
                else:
                    uc.mem_write(addr, struct.pack("<QQ", rhs, high_lanes[rt]))
            else:
                width = 2 if ((ins >> 6) & 31) == 0x16 else 4
                values = bytearray()
                for pos in range(0, 8, width):
                    for src in (rhs, lhs):
                        values.extend(src.to_bytes(8, "little")[pos:pos + width])
                if rd:
                    low, high = struct.unpack("<QQ", values)
                    uc.reg_write(reg.UC_MIPS_REG_0 + rd, low)
                    high_lanes[rd] = high
            return
        # EE quadword saves/restores: only low 32-bit scalar register lanes are live here.
        if pc == 0x312688:
            fmt = string(get("a1"))
            assert fmt in (br"tegfiles\%d.teg", b"bigfiles\\%d.big", b"%d", b"missions/%d.bin", b"cutseq/mark%i/xmlpack.bin", b"cutseq/frank%i/xmlpack.bin")
            path = fmt % get("a2")
            uc.mem_write(get("a0"), path + b"\0")
            put(v0=len(path), pc=get("ra"))
        elif pc == 0x2A69C8:  # observe the original submission wrapper
            request.update(
                path=string(get("a0")).decode(),
                buffer=get("a1"),
                limit=get("a2"),
                callback=get("a3"),
                user=get("t0"),
            )
        elif pc == 0x331440:  # sampled SIF client status
            put(v0=int(rpc_busy), pc=get("ra"))
        elif pc == 0x32EFC8:  # cache maintenance
            put(v0=0, pc=get("ra"))
        elif pc == 0x331250:
            sends.append((get("a3"), get("t0")))
            put(v0=0, pc=get("ra"))
        elif pc == 0x26DEB8:
            callbacks.append((get("a0"), get("a1"), get("a2")))
        elif pc == 0x2A2198:
            checksum_passes.append((get("a3") & 0xFFFFFFFF, get("v1") & 0xFFFFFFFF))
        elif pc in (0x26DEA8, 0x26DEE0):  # EE ei; interrupt state is outside this replay
            put(pc=pc + 4)
        elif pc == 0x311A98 and (get("a0") in (0x3A8A40, 0x3A8A80) or get("ra") == 0x298228):
            length = 32 if get("ra") == 0x298228 else 16
            assert get("a1") == 0 and get("a2") == length
            uc.mem_write(get("a0"), bytes(length))
            put(v0=get("a0"), pc=get("ra"))
        elif pc == 0x29DDB0 and get("ra") == 0x2A6B04:
            assert get("a0") == 64 and 0 < get("a1") < 0x20000
            put(v0=0xCB0000, pc=get("ra"))  # aligned mission payload backing
        elif pc in (0x13C608, 0x13C60C, 0x13C76C, 0x13C788, 0x13CCE0, 0x13CCE8,
                    0x13D488, 0x13D520, 0x13D524, 0x1CD450, 0x1CD454, 0x1CDD1C):
            # R5900 MIN.S/MAX.S in the car camera, with finite replay operands.
            ins = word(pc)
            assert ins >> 21 == 0x230 and ins & 63 in (0x28, 0x29)
            fs, ft, fd = ((ins >> shift) & 31 for shift in (11, 16, 6))
            left, right = (uc.reg_read(reg.UC_MIPS_REG_F0 + r) & 0xFFFFFFFF for r in (fs, ft))
            a, b = struct.unpack("<2f", struct.pack("<2I", left, right))
            assert math.isfinite(a) and math.isfinite(b)
            select_left = (a <= b) if ins & 63 == 0x29 else (a >= b)
            uc.reg_write(reg.UC_MIPS_REG_F0 + fd, left if select_left else right)
            put(pc=pc + 4)
        elif pc == 0x13981C:  # EE min.s f0,f0,f4 for the finite transition times.
            elapsed = uc.reg_read(reg.UC_MIPS_REG_F0)
            duration = uc.reg_read(reg.UC_MIPS_REG_F4)
            elapsed_f, duration_f = struct.unpack("<2f", struct.pack("<2I", elapsed & 0xFFFFFFFF, duration & 0xFFFFFFFF))
            if elapsed_f > duration_f:
                uc.reg_write(reg.UC_MIPS_REG_F0, duration)
            put(pc=pc + 4)
        elif pc == 0x1378E8:
            direction = xyz(get("sp"))
            dx, dy, dz = direction
            length = math.hypot(dx, dy, dz)
            assert length == 0 or math.isclose(length, 1.0, abs_tol=2e-6)
            pitch, yaw = struct.unpack("<2f", uc.mem_read(get("sp") + 0x10, 8))
            assert math.isclose(pitch, math.atan2(dy, math.hypot(dx, dz)), abs_tol=1e-5)
            assert math.isclose(yaw, -math.atan2(dx, dz), abs_tol=1e-5)
            # Matrix rows store side, up, forward and translation. The
            # reflected side axis gives the unrolled basis determinant -1.
            planar = math.hypot(dx, dz)
            side = (-dz / planar, 0.0, dx / planar) if planar else (-1.0, 0.0, 0.0)
            forward = direction if length else (0.0, 0.0, 1.0)
            up = cross(side, forward)
            roll = struct.unpack("<f", uc.mem_read(get("sp") + 0x18, 4))[0]
            c, sn = math.cos(roll), math.sin(roll)
            rolled_side = tuple(c*r + sn*u for r, u in zip(side, up))
            rolled_up = tuple(c*u - sn*r for r, u in zip(side, up))
            for i, axis in enumerate((rolled_side, rolled_up, forward)):
                assert all(abs(a-b) < 2e-5 for a,b in zip(xyz(get("s1") + i*16), axis))
        elif pc == 0x1F1890 and get("ra") == 0x139938:
            submitted_fov = fpr(reg.UC_MIPS_REG_F12)
            put(pc=get("ra"))  # projection and field of view
        elif pc == 0x1F1708 and get("ra") == 0x139944:
            assert uc.mem_read(get("s0") + 0x80, 64) == uc.mem_read(get("a1"), 64)
            put(pc=0x1F182C)  # pose copied; skip render matrix derivation
        elif building_camera and pc == 0x311A98:
            assert get("a0") == 0x35D710 and get("a1") == 0 and get("a2") == 0x28
            uc.mem_write(get("a0"), bytes(0x28))
            put(v0=get("a0"), pc=get("ra"))
        elif building_camera and pc in (0x29DE98, 0x29DED8):
            length = get("a0")
            assert 0 < length <= 0x640
            put(v0=pool_backing, pc=get("ra"))
            pool_backing += (length + 15) & ~15
            assert pool_backing < pool_limit
        elif pc == 0x29DE98 and get("ra") == 0x295920:
            assert get("a0") == 0x470
            put(v0=0xCA0000, pc=get("ra"))
        elif pc == 0x29DED8 and get("ra") in (0x137BF4, 0x137C4C, 0x137D68, 0x137DA8):
            length = get("a0")
            assert length in (80, 96)
            put(v0=pool_backing, pc=get("ra"))
            pool_backing += length
        elif pc == 0x29DE98 and get("ra") == 0x29AFD4:
            assert get("a0") == 0x1D0
            put(v0=0xC94000, pc=get("ra"))
        elif pc == 0x29DED8:
            tables = {resident_capacity * 4: ARRAY, (0x57E4 - 3000) * 4: texture_table}
            put(v0=tables[get("a0")], pc=get("ra"))
        elif pc == 0x29DD70:
            size_needed = get("a0")
            assert 0 < size_needed < 0x10000
            put(v0=pool_backing, pc=get("ra"))
            pool_backing += (size_needed + 15) & ~15
            assert pool_backing < pool_limit
        elif pc == 0x1F98B0:
            assert get("a0") == 0x18
            models.append(0x860000 + len(models) * 0x20)
            put(v0=models[-1], pc=get("ra"))
        elif pc == 0x270278:
            head = word(get("sp"))
            count = word(get("sp") + 8)
            first_cell_models = 0
            for _ in range(count):
                assert head != 0
                record = word(head)
                raw_offset = struct.unpack_from("<I", active_payload, record - active_buffer + 0x60)[0]
                assert active_payload[raw_offset:raw_offset + 6] == b"model\0"
                wrapper = word(record + 0x60)
                assert wrapper in models and wrapper == word(active_buffer + raw_offset + 0xC)
                assert word(wrapper + 0x10) == active_buffer + raw_offset + 0x10
                first_cell_models += raw_offset < len(c361)
                head = word(head + 4)
            assert head == 0
            instance_counts.append(count)
            first_cell_model_counts.append(first_cell_models)
        elif pc == 0x205308:  # authored allocator backing
            assert get("a0") == 0x88
            allocated.append(OBJECT + len(allocated) * 0x100)
            put(v0=allocated[-1], pc=get("ra"))
        elif pc == 0x3118E4 and pfs_iop and get("a2") == 48 and get("ra") == 0x2A200C:
            active_desc = word(0x3AD030) + get("s1")
            assert get("a1") == word(active_desc + 0x60)
            assert get("a0") == word(active_desc + 0x6C) + word(active_desc + 0x68) - 48
            uc.mem_write(get("a0"), bytes(uc.mem_read(get("a1"), 48)))
            put(v0=get("a0"), pc=get("ra"))
        elif pc == 0x3129C4:  # strcat: select the original scalar terminator scan.
            put(a0=get("s0"), pc=0x312AA0)
        elif pc == 0x312D30:
            put(v0=len(string(get("a0"))), pc=get("ra"))
        elif pc == 0x312C1C:
            uc.mem_write(get("a0"), string(get("a1")) + b"\0")
            put(v0=get("a0"), pc=get("ra"))
        elif pc == 0x312AD8:  # equality is all this caller uses
            put(v0=int(string(get("a0")) != string(get("a1"))), pc=get("ra"))
        elif pc == 0x1FED28 and scene:
            if get("ra") == 0x205B90:
                record = get("s1")
                obj = get("a0")
                offset = record - active_buffer + 0x20
                assert bytes(uc.mem_read(obj + 0x20, 64)) == active_payload[offset:offset+64]
                assert bytes(uc.mem_read(record + 0x20, 64)) == identity
                transform_copies += 1
            put(pc=get("ra"))  # vector transform boundary
        elif pc == 0x2702AC:
            obj = get("s0")
            ident = word(obj)
            assert word(ARRAY + ident * 4) == obj
            publications.append(ident)
        elif pc == 0x2059A0 and not scene:  # higher-level scene object construction
            put(pc=get("ra"))

    cpu.hook_add(UC_HOOK_CODE, hook)
    put(sp=STACK)
    if full_group and scene:
        # Inspect primary-camera startup on separate storage. The transition
        # replay below keeps its own render target and projection boundary.
        lens, lens_stack = 0x800000, 0x804000
        initial_cpu, initial_lanes = cpu.context_save(), high_lanes.copy()
        run(0x1F2920, 0x1F1890, sp=lens_stack, v0=lens)
        assert get("a0") == lens and get("ra") == 0x1F1454
        assert struct.unpack("<2f", cpu.mem_read(lens + 0xDC, 8)) == (640, 448)
        aspect = struct.unpack("<f", cpu.mem_read(lens + 0x314, 4))[0]
        assert math.isclose(aspect, 4/3, rel_tol=1e-6)
        initial_fov = fpr(reg.UC_MIPS_REG_F12)
        assert math.isclose(initial_fov, 56.36, abs_tol=1e-5)
        run(0x1F1454, 0x1F1468)  # original near/far stores after projection
        run(0x1F1890, 0x308138, sp=lens_stack, a0=lens)
        assert math.isclose(fpr(reg.UC_MIPS_REG_F12), math.radians(initial_fov)/2, abs_tol=1e-6)
        assert fpr(reg.UC_MIPS_REG_F20) == 480
        run(0x1F19A0, 0x1F19D4, sp=lens_stack, a0=lens)
        assert (fpr(reg.UC_MIPS_REG_F2), fpr(reg.UC_MIPS_REG_F0)) == (4, 100000)
        # Change the near clip field while holding the angle inputs fixed.
        # The original depth routine reads it independently of the tangent.
        cpu.mem_write(lens + 0xD4, struct.pack("<f", 8.0))
        cpu.reg_write(reg.UC_MIPS_REG_F12, struct.unpack("<I", struct.pack("<f", initial_fov))[0])
        run(0x1F1890, 0x308138, sp=lens_stack, a0=lens)
        assert math.isclose(fpr(reg.UC_MIPS_REG_F12), math.radians(initial_fov)/2, abs_tol=1e-6)
        run(0x1F19A0, 0x1F19D4, sp=lens_stack, a0=lens)
        assert (fpr(reg.UC_MIPS_REG_F2), fpr(reg.UC_MIPS_REG_F0)) == (8, 100000)
        cpu.context_restore(initial_cpu)
        high_lanes[:] = initial_lanes
        cpu.mem_write(0xC94000, b"\xa5" * 0x1D0)
        call(0x29AF58, a0=1, a1=0)
        assert word(0x3AAE70) == 0
        call(0x29AF58, a0=1, a1=0xFFFF)
        owner = word(0x3AAE70)
        assert owner == 0xC94000 and word(owner + 0xC4) == 0
        assert word(owner + 0x118) == 0xA5A5A5A5
    call(0x2A41A0, a0=0x851000, a1=3000, a2=0x57E4)
    write(0x3ADE30, get("v0"))
    assert word(0x851008) == texture_table
    call(0x1FBA38, a1=0x870000)
    write(0x3F1748 + 0x14, 0x870000)
    write(0x3F1748 + 0xC, 0)
    # Enter after the header allocation. Poison storage to verify the original zero loop.
    map_base = 0x900000
    cpu.mem_write(map_base, metadata)
    write(0x3A44BC, map_base)
    cpu.mem_write(ARRAY, bytes([0xFF]) * (resident_capacity * 4))
    run(0x26DDF4, 0x26DE40, v0=TABLE, s0=0x3A0000, s2=GLOBAL)
    assert word(GLOBAL) == TABLE and word(TABLE) == resident_capacity and word(TABLE + 4) == ARRAY
    assert bytes(cpu.mem_read(ARRAY, resident_capacity * 4)) == bytes(resident_capacity * 4)
    write(
        ARRAY + 4 * 360, 0 if cold_pair else 0xB40100
    )  # neighboring cell already resident in this control
    write(0x3A44B4, BUFFER)
    run(0x26DD14, 0x26DD94, t3=map_base, a1=word(map_base + 0xC))
    assert word(0x3A44BC) == map_base
    map_cells = word(0x3A44C4)
    for ident in (360, 361, 362):
        pos = map_cells + (ident - word(map_base + 4)) * 10
        x, z, group_id = struct.unpack("<hhH", cpu.mem_read(pos, 6))
        print("map cell", ident, "group", group_id, "position", x * 32, z * 32)
        write(0x3A4348, ident)
        run(0x271564, 0x26F1E0, v0=0x3A0000, s5=0x3A0000)
        assert (
            get("a0"),
            get("a1"),
            get("a2") & 0xFFFFFFFF,
            get("t0") & 0xFFFFFFFF,
        ) == (group_id, ident, (x * 32) & 0xFFFFFFFF, (z * 32) & 0xFFFFFFFF)
    write(0x3A4348, 361)

    def observe(label):
        call(0x206688, a0=361)
        resident = get("v0")
        assert word(ARRAY + 360 * 4) == (0 if cold_pair else 0xB40100)
        print(
            f"{label}: request_state={word(SLOT + 4)} slot361=0x{word(ARRAY + 361 * 4):08x} lookup361=0x{resident:08x}"
        )
        return resident

    assert observe("absent") == 0
    # Distinct EE submission and IOP reply rings. A -6 reply status marks a free entry.
    write(0x3AD030, descriptor)
    write(0x3AD034, reply)
    write(0x3ACEFC, pak_header)
    cpu.mem_write(pak_header, header)
    write(0x3ACF00, pak_header + groups)
    for p in range(groups, records, 0x74):
        write(pak_header + p + 0x70, pak_header + records + word(pak_header + p + 0x70))
    write(0x3ACC10, pak_header + records + word(pak_header + 0x194))
    write(0x3ACC18, 15)  # C-format PAK with checksummed directory entries
    call(0x2A0678)
    write(0x3ACC0C, 16)
    for index in range(64):
        assert word(descriptor + index * 128 + 0x60) == reply + index * 128
        assert word(reply + index * 128 + 0x44) == 0xFFFFFFFA
    run(0x271564, 0x2715D0, v0=0x3A0000, s5=0x3A0000)
    assert request == dict(
        path="bigfiles\\1.big",
        buffer=BUFFER,
        limit=0x80000,
        callback=0x26DEB8,
        user=SLOT,
    )
    assert word(SLOT + 4) == 4 and observe("request accepted") == 0
    # Retirement cannot cancel an outstanding read. The same descriptor and
    # callback must still complete the request after the refusal.
    slot_before = bytes(cpu.mem_read(SLOT, 0x1C))
    call(0x2703E8, a0=SLOT)
    assert get("v0") == 0 and bytes(cpu.mem_read(SLOT, 0x1C)) == slot_before
    assert sends == [(descriptor, 0x70)]
    assert [word(descriptor + k) for k in (0x64, 0x68, 0x6C, 0x70, 0x74, 0x78)] == [
        sector,
        size,
        BUFFER,
        checksum,
        request["callback"],
        SLOT,
    ]
    assert word(reply + 0x44) == 0xFFFFFFFE
    if cold_pair and not retry_control:
        # Fork the first outstanding request. A distinct group can occupy the
        # next slot, and its completion is independent of the earlier read.
        overlap_ram = bytes(cpu.mem_read(0x100000, 0xD00000))
        overlap_regs = cpu.context_save()
        overlap_lanes = high_lanes.copy()
        first_request = dict(request)
        first_slot = bytes(cpu.mem_read(SLOT, 0x1C))
        first_descriptor = bytes(cpu.mem_read(descriptor, 128))
        call(0x26E050, a0=first, a1=77)
        assert sends == [(descriptor, 0x70)] and bytes(cpu.mem_read(SLOT, 0x1C)) == first_slot
        assert word(0x3A4334) == word(0x3A4340) == 0
        call(0x26E050, a0=2, a1=77)
        slot_b, desc_b, reply_b = SLOT + 0x1C, descriptor + 128, reply + 128
        assert sends == [(descriptor, 0x70), (desc_b, 0x70)]
        assert bytes(cpu.mem_read(descriptor, 128)) == first_descriptor
        assert bytes(cpu.mem_read(SLOT, 0x1C)) == first_slot
        assert (word(slot_b), word(slot_b + 4), word(slot_b + 8)) == (2, 4, 77)
        assert (word(0x3A4334), word(0x3A4340)) == (2, 100)
        assert (word(desc_b + 0x60), word(desc_b + 0x74), word(desc_b + 0x78)) == (reply_b, 0x26DEB8, slot_b)
        size_b, buffer_b = word(desc_b + 0x68), word(desc_b + 0x6C)
        assert (size_b, buffer_b) == (521520, BUFFER + 0x80000)
        call(0x26E050, a0=2, a1=13)
        assert len(sends) == 2 and word(slot_b + 8) == 77
        first_done = (BUFFER, size, SLOT)
        second_done = (buffer_b, size_b, slot_b)
        if pfs_iop:
            from replay_pfs_iop import PfsWorker
            second_worker = PfsWorker(iso, cpu, PACK // 2048)
            # Both equal-priority requests reach one IOP server before its
            # worker advances. Each completion runs the original worker loop.
            assert cpu.mem_read(descriptor + 0x5F, 1) == cpu.mem_read(desc_b + 0x5F, 1)
            second_worker.enqueue(descriptor)
            second_worker.enqueue(desc_b)
            assert not second_worker.dmas and not second_worker.reads and not second_worker.calls
            second_worker.complete(descriptor, reply)
            call(0x2A1F60)
            assert callbacks == [first_done] and checksum_passes == [(checksum, checksum)]
            assert (word(SLOT + 4), word(slot_b + 4)) == (5, 4)
            assert word(reply_b + 0x44) == 0xFFFFFFFE and word(0x3AD03C) == size_b
            second_worker.complete(desc_b, reply_b)
            call(0x2A1F60)
            assert callbacks == [first_done, second_done] and checksum_passes[-1] == (0x7D974B76, 0x7D974B76)
        else:
            # Supply group 2 first as a separate control for the EE poller.
            with iso.open("rb") as disc:
                disc.seek(PACK + word(desc_b + 0x64)*2048)
                cpu.mem_write(buffer_b, disc.read(size_b))
            write(reply_b + 0x40, 0)
            write(reply_b + 0x44, 0)
            call(0x2A1F60)
            assert callbacks == [second_done] and word(slot_b + 4) == 5
            assert checksum_passes == [(0x7D974B76, 0x7D974B76)]
            assert word(reply + 0x44) == 0xFFFFFFFE and word(0x3AD03C) == size
            assert bytes(cpu.mem_read(SLOT, 0x1C)) == first_slot
            assert bytes(cpu.mem_read(descriptor, 128)) == first_descriptor
            cpu.mem_write(BUFFER, transfer)
            write(reply + 0x40, 0)
            write(reply + 0x44, 0)
            call(0x2A1F60)
            assert callbacks == [second_done, first_done] and checksum_passes[-1] == (checksum, checksum)
        assert word(SLOT + 4) == word(slot_b + 4) == 5 and word(0x3AD03C) == 0
        cpu.mem_write(0x100000, overlap_ram)
        del overlap_ram
        cpu.context_restore(overlap_regs)
        high_lanes[:] = overlap_lanes
        del sends[1:]
        callbacks.clear()
        checksum_passes.clear()
        request.clear()
        request.update(first_request)
    # A duplicate group request and a completion poll while busy must have no effect.
    call(0x26E050, a0=first, a1=0)
    call(0x2A1F60)
    assert len(sends) == 1 and word(SLOT + 4) == 4 and observe("busy poll") == 0
    if pfs_iop:
        from replay_pfs_iop import PfsWorker
        worker = PfsWorker(iso, cpu, PACK // 2048)
        worker.deliver(descriptor, reply)
    else:
        cpu.mem_write(BUFFER, transfer[:-4] if retry_control else transfer)
        write(reply + 0x40, 4 if retry_control else 0)
        write(reply + 0x44, 0)
        if retry_control:
            cpu.mem_write(reply, transfer[-4:])
    if retry_control:
        tail_address = BUFFER + size - 4
        write(tail_address, int.from_bytes(transfer[-4:], "little") ^ 0xFFFFFFFF)
        # Change one bit in the supplied payload; keep the PAK, size and request fixed.
        write(BUFFER,word(BUFFER)^0x8000)
        call(0x2A1F60)
        assert not callbacks
        assert bytes(cpu.mem_read(tail_address, 4)) == transfer[-4:]
        assert checksum_passes == [(checksum^0x8000,checksum)]
        assert sends == [(descriptor,0x70),(descriptor+128,0x70)]
        assert word(descriptor+0x74)==0 and word(reply+0x44)==0xfffffffa
        assert observe("checksum retry")==0 and word(SLOT+4)==4
        descriptor += 128
        reply += 128
        assert word(descriptor+0x74)==0x26deb8 and word(descriptor+0x78)==SLOT
        assert word(reply+0x44)==0xfffffffe
        if pfs_iop:
            worker.deliver(descriptor, reply)
        else:
            write(BUFFER, word(BUFFER) ^ 0x8000)
            cpu.mem_write(reply, transfer[-4:])
            write(reply + 0x40, 4)
            write(reply + 0x44, 0)
    call(0x2A1F60)
    assert bytes(cpu.mem_read(BUFFER, size)) == transfer
    assert callbacks == [(BUFFER, size, SLOT)]
    assert checksum_passes[-1:] == [(checksum, checksum)] and checksum == 0x66BDBE6E
    assert word(descriptor + 0x74) == 0 and word(reply + 0x44) == 0xFFFFFFFA
    assert word(SLOT + 0xC) == BUFFER and word(SLOT + 0x10) == size
    print(
        f"EE completion dispatched, checksum={checksum:#010x}, callback cleared, reply slot free"
    )
    assert word(0x3AD03C) == 0
    assert word(SLOT + 4) == 5 and observe("completion callback") == 0
    # Fork at completion: the group can be discarded before parser startup.
    # Replay the normal parser path below with the same completed-read slot.
    slot_before = bytes(cpu.mem_read(SLOT, 0x1C))
    call(0x2703E8, a0=SLOT)
    assert get("v0") == 1 and bytes(cpu.mem_read(SLOT, 0x1C)) == bytes(12) + slot_before[12:]
    assert word(ARRAY + 361*4) == 0
    cpu.mem_write(SLOT, slot_before)
    run(0x2701E8, 0x27032C, s1=SLOT, s6=1)
    assert word(SLOT + 4) == 6 and observe("pending parse") == 0
    if cold_pair:
        # Empty optional post-publication registries for this control.
        write(0x3A3538, 0x850000)
        if full_group and scene:
            # Interleave a move at the first actual publication in one parser
            # update. Preserve its CPU frame while running the observer's calls.
            run(0x2701E8, 0x2702AC, s1=SLOT, s6=1)
            assert word(ARRAY + 361*4) and word(ARRAY + 360*4) == 0
            parser_cpu = cpu.context_save()
            parser_lanes = high_lanes.copy()
            put(sp=0xC84000)
            probe, points = 0xC81000, 0xC82000
            write(probe + 0x24, 0x3C8DE8)
            corners = [struct.unpack_from("<3f", c360, i) for i in range(0x70, 0xB0, 16)]
            center = tuple(sum(axis) / 4 for axis in zip(*corners))
            normal = cross(delta(corners[0], corners[3]), delta(corners[2], corners[3]))
            norm = math.sqrt(dot(normal, normal))
            unit = tuple(x / norm for x in normal)
            for i, distance in enumerate((-4, 4)):
                point = tuple(c + distance*n for c, n in zip(center, unit))
                cpu.mem_write(points + 16*i, struct.pack("<4f", *point, 1))
            call(0x1C1FB8, a0=probe, a1=points, a2=361)
            before_move = bytes(cpu.mem_read(probe, 0x30))
            call(0x1C20B8, a0=probe, a1=probe, a2=points + 16)
            assert get("v0") == 0 and bytes(cpu.mem_read(probe, 0x30)) == before_move
            cpu.context_restore(parser_cpu)
            high_lanes[:] = parser_lanes
            run(0x2702AC, 0x270330)
            assert word(ARRAY + 360*4)
            call(0x1C20B8, a0=probe, a1=probe, a2=points + 16)
            assert get("v0") == 1 and word(probe + 0x20) == 360
            print("Identical 361 -> 360 move failed before cell 360 publication and succeeded after it")
        else:
            run(0x2701E8, 0x270330, s1=SLOT, s6=1)
        assert instance_counts == [36, 55] and first_cell_model_counts == [36, 16]
        assert scene or word(0x3F1748 + 0xC) == 0
        assert publications == [361, 360]
        # The parser has published two cells and still owns the slot.
        slot_before = bytes(cpu.mem_read(SLOT, 0x1C))
        published_pair = bytes(cpu.mem_read(ARRAY + 360*4, 8))
        assert word(SLOT + 4) == 6 and all(struct.unpack("<II", published_pair))
        call(0x2703E8, a0=SLOT)
        assert get("v0") == 0 and bytes(cpu.mem_read(SLOT, 0x1C)) == slot_before
        assert bytes(cpu.mem_read(ARRAY + 360*4, 8)) == published_pair
        assert word(SLOT + 0x14) == BUFFER + len(c361) + len(c360)
        assert word(SLOT + 0x18) == size - len(c361) - len(c360)
        assert word(SLOT + 4) == 6
        for ident, obj, start, neighbor_offset, neighbor in (
            (361, OBJECT, BUFFER, 0, 360),
            (360, OBJECT + 0x100, BUFFER + len(c361), 0x50, 361),
        ):
            call(0x206688, a0=ident)
            assert get("v0") == obj and word(obj) == ident
            portal = word(obj + 4)
            assert portal == start + 0x10 and word(portal + 0xC) == portal + 0x50
            assert word(portal + 0x50 + 0xC) == 0
            assert word(portal + neighbor_offset + 4) == neighbor
        image_groups = []
        for data, start in ((c361, BUFFER), (c360, BUFFER + len(c361))):
            offset = 0
            group = []
            while offset < len(data):
                length, tag_id = struct.unpack_from("<II", data, offset + 8)
                if data[offset:offset + 7] == b"image16":
                    index = tag_id & 0xFFFF
                    entry = texture_table + 4 * (index - 3000)
                    record = word(entry)
                    assert record and word(record + 0x18) == start + offset + 16
                    assert int.from_bytes(cpu.mem_read(record, 2), "little") == index
                    group.append(entry)
                offset += length + 16
            image_groups.append(group)
        first_images, second_images = image_groups
        assert (len(first_images), len(second_images)) == (21, 22)
        assert len(set(first_images + second_images)) == 43
        if full_group:
            expected = []
            offset = 0
            while offset < len(transfer):
                length, tag_id = struct.unpack_from("<II", transfer, offset + 8)
                if transfer[offset:offset + 7] == b"fileEnd":
                    expected.append(tag_id)
                offset += length + 16
            assert offset == len(transfer) and len(expected) == 23
            for index in range(2, len(expected), 2):
                run(0x2701E8, 0x270330, s1=SLOT, s6=1)
                assert publications == expected[:index + 2]
            assert sum(instance_counts) == 953 and len(models) == 376
            assert word(SLOT + 4) == 9 and word(SLOT + 0x18) == 0
            for ident in expected:
                call(0x206688, a0=ident)
                assert get("v0") != 0 and word(get("v0")) == ident
            # Cell 347 has four retail portal records. Compare each published
            # pointer against the on-disc offsets before exercising a reordered copy.
            head = word(word(ARRAY + 347*4) + 4)
            offset = head - BUFFER - 16
            assert struct.unpack_from("<8sII", transfer, offset) == (b"portals\0", 4*0x50, 0)
            neighbors = [353, 365, 352, 346]
            for i, neighbor in enumerate(neighbors):
                pos = i*0x50
                raw_link = struct.unpack_from("<i", transfer, offset + 16 + pos + 12)[0]
                assert raw_link == ((i+1)*0x50 if i < 3 else -1)
                assert word(head + pos + 4) == neighbor
                assert word(head + pos + 12) == (head + raw_link if raw_link >= 0 else 0)
            test_chunk, test_obj = 0xCAB400, 0xCAB600
            cpu.mem_write(test_chunk, transfer[offset:offset + 16 + 4*0x50])
            test_head = test_chunk + 16
            # Keep records in place and change only their links to visit 0,2,1,3.
            for i, link in enumerate([0xA0, 0xF0, 0x50, -1]):
                write(test_head + i*0x50 + 12, link)
            run(0x274500, 0x274B3C, a3=0x3A0000, s2=test_chunk, s3=test_obj, sp=STACK)
            entry = word(test_obj + 4)
            for i in (0, 2, 1, 3):
                assert entry == test_head + i*0x50 and word(entry + 4) == neighbors[i]
                assert bytes(cpu.mem_read(entry + 16, 64)) == transfer[offset + 32 + i*0x50:offset + 96 + i*0x50]
                entry = word(entry + 12)
            assert entry == 0
            print("Full group: 23 resident cells, 953 instance links, state 9 after 12 updates")
        if scene and full_group:
            call(0x1DDD00, a0=0x370D60)
            write(0x3AED5C, 0xC90000)
            assert {0x29B01C, 0x29B028} <= visited
            assert transform_copies == 96
            # The bootstrap uses a signed byte plus one. The separate five-slot
            # dispatcher has two indices that share one block in the original.
            initial_state = bytes(cpu.mem_read(0x3AAEA6, 1))
            for state, block in ((255, 0x295838), (0, 0x295870), (1, 0x2958C0),
                                 (2, 0x295A20), (3, 0x295A64), (4, 0x295A94),
                                 (254, 0x295A94)):
                cpu.mem_write(0x3AAEA6, bytes([state]))
                run(0x2957E0, block, a0=0, sp=STACK, ra=RETURN)
            cpu.mem_write(0x3AAEA6, initial_state)
            for mode, block in enumerate((0x2726BC, 0x2726D0, 0x272928, 0x272C6C,
                                          0x2726BC, 0x272FDC)):
                run(0x272668, block, a2=mode, sp=STACK, ra=RETURN)
            for entry, blocks in (
                (0x1812C8, (0x181340, 0x1812F8, 0x181300, 0x18130C, 0x181318, 0x181328,
                            0x181330, 0x181354, 0x18134C, 0x181354)),
                (0x251468, (0x251498, 0x2514A4, 0x2514BC, 0x2514C8, 0x251514, 0x2514D4,
                            0x2514EC, 0x251504, 0x251514)),
            ):
                # The last item is the fallback for index == number of entries.
                for mode, block in enumerate(blocks):
                    run(entry, block, a1=mode, sp=STACK, ra=RETURN)
            put(sp=STACK)
            # Replay the subject update tail with the real group-1 portals resident.
            subject, context, target = 0xCA0000, 0xCA1000, 0xCA2000
            write(0x3AAE48, context)
            building_camera = True
            call(0x13A0B0, a0=1, a1=0xFFFF)
            building_camera = False
            default_mode = word(0x35D728)
            assert default_mode and word(default_mode + 0x50) == 0x3C54C8
            assert word(0x35D800) == 100 and word(0x35D818) == 1
            call(0x2A3D20)
            event_head = word(0x3ADCE4)
            event = word(0x3E51C4)
            assert event_head == 0x3E51C0 and word(event_head) == 0
            run(0x295914, 0x295950, s1=0x3B0000)
            assert word(context + 0xC) == subject and word(subject + 0x154) == 0x3C8DE8
            assert word(subject + 0x130) == 0 and word(subject + 0x150) == 0xFFFFFFFF
            assert word(event_head) == event and word(event + 0xC) == subject
            assert word(event + 8) == 3 and word(event + 0x10) == 0x139E50
            assert string(event + 0x14) == b"cam"
            call(0x2A3E10, a0=0x139E50, a1=subject)
            assert get("v0") == event
            # Follow the second registered callback through priority insertion,
            # input dispatch, and removal of the camera during a registry pass.
            event_ram = bytes(cpu.mem_read(0x100000, 0xD00000))
            event_regs, event_lanes = cpu.context_save(), high_lanes.copy()
            pause = word(0x3E51C4)
            next_free = word(pause)
            for _ in range(2):
                run(0x297C74, 0x297CAC, s0=0x2A0000)
                assert word(event_head) == pause and word(pause) == event
                assert word(event + 4) == pause and word(0x3E51C4) == next_free
                assert word(pause + 8) == 0 and word(pause + 0x10) == 0x29A9B0
                assert string(pause + 0x14) == b"pause"
            pad = 0xC9F000
            write(context + 4, pad)
            write(0x3AB254, 0x29A4F0)
            write(0x3AB1C8, 0)
            write(0x3AB260, 0)
            write(0x3A5ED0, 0)
            write(0x3AAE50, 0)
            write(0x3AAE38, 0)
            write(0x397C0C, 0)
            write(0x3AE340, 0)
            write(subject, 0)
            write(pad + 0xC, 0x800)
            for tick in range(1, 11):
                run(0x29A4C8, 0x29A9B0, a0=0, ra=RETURN)
                assert get("a0") == pause
                run(0x29A9B0, 0x139E50)
                assert get("a0") == event
                assert word(0x3AB1C8) == (tick if tick < 10 else 0)
                assert word(0x3AB260) == (0 if tick < 10 else context)
                run(0x139E50, RETURN)
            assert word(0x3AB258) == 0x29A808 and word(0x3AB254) == 0
            write(0x3AE340, 1)
            call(0x29A4C8, a0=0)
            assert word(event_head) == pause and word(pause) == 0
            assert word(0x3E51C4) == event and word(event) == next_free
            call(0x2A3E10, a0=0x139E50, a1=subject)
            assert get("v0") == 0
            cpu.mem_write(0x100000, event_ram)
            cpu.context_restore(event_regs)
            high_lanes[:] = event_lanes
            write(0x3AE340, 0)
            run(0x29A4C8, 0x139140, a0=0, ra=RETURN)
            assert get("a0") == subject
            # An inactive camera returns immediately through the registered caller.
            write(subject, 0)
            run(0x139140, RETURN)
            write(subject, 1)
            write(0x38CED8, 0)
            write(subject + 0x1B4, target)
            write(subject + 0x2C0, 1)
            write(0x35D708, 1)
            # Use the original VU sign mask as an independent check for all four
            # edges of both on-disc windings. The CPU accepts either common sign.
            for ident, neighbor in ((360, 361), (361, 360)):
                portal = word(word(ARRAY + ident*4) + 4)
                while portal and word(portal + 4) != neighbor:
                    portal = word(portal + 0xC)
                assert portal
                plane, n_addr, test_point = 0xCAA000, 0xCAA010, 0xCAA020
                call(0x206350, a0=portal, a1=ident, a2=plane, a3=n_addr)
                n = xyz(n_addr)
                assert abs(dot(n, n) - 1) < 0.00001
                assert abs(dot(n, unit) - (1 if ident == 360 else -1)) < 0.00001
                vertices = [xyz(portal + 0x10 + 16*i) for i in range(4)]
                for edge_index in range(-1, 4):
                    point = center
                    if edge_index >= 0:
                        v, w = vertices[edge_index], vertices[(edge_index + 1) % 4]
                        point = tuple(c + 1.25*((x + y)/2 - c) for x, y, c in zip(v, w, center))
                    cpu.mem_write(test_point, struct.pack("<4f", *point, 1))
                    run(0x1CB4B8, 0x1CB58C, a0=portal + 0x10, a1=n_addr, a2=test_point, ra=RETURN)
                    sign_mask = get("v0") & 0xF0
                    run(0x1CB58C, RETURN)
                    assert get("v0") == (edge_index == -1)
                    if edge_index == -1:
                        center_mask = sign_mask
                        assert center_mask in (0, 0xF0)
                    else:
                        assert sign_mask == center_mask ^ (0x80 >> edge_index)
            # Aim one camera movement segment through the centers of two
            # retail portal quads. Start and finish four units beyond the planes.
            seam_centers = []
            for source, neighbor in [(361, 360), (360, 359)]:
                portal = word(word(ARRAY + source*4) + 4)
                while portal and word(portal + 4) != neighbor:
                    portal = word(portal + 0xC)
                assert portal
                vertices = [xyz(portal + 0x10 + j*16) for j in range(4)]
                seam_centers.append(tuple(sum(axis)/4 for axis in zip(*vertices)))
            direction = delta(seam_centers[1], seam_centers[0])
            length = math.sqrt(dot(direction, direction))
            ends = [struct.pack("<4f", *(v + side*4*d/length for v, d in zip(mid, direction)), 1)
                    for mid, side in zip(seam_centers, [-1, 1])]
            visited_cells = []
            def observe_crossing(_uc, _pc, _size, _data):
                # The destination tracker is committed after the final search.
                assert word(subject + 0x150) == source
                visited_cells.append(word(get("a2")))
            watch = cpu.hook_add(UC_HOOK_CODE, observe_crossing, begin=0x206410, end=0x206410)
            for source, dest, absent, path in [(361, 359, 0, [361, 360, 359]),
                                              (359, 361, 0, [359, 360, 361]),
                                              (361, 354, 0, [361, 360, 359, 7663, 358, 357, 354]),
                                              (361, 359, 359, [361, 360]), (361, 359, 360, [361])]:
                start, goal = ends if source == 361 else reversed(ends)
                if dest == 354:
                    # Deliberately extend the same ray to exercise six crossings.
                    far = [v + 24000*d/length for v, d in zip(seam_centers[1], direction)]
                    goal = struct.pack("<4f", *far, 1)
                cpu.mem_write(subject + 0x100, start)
                cpu.mem_write(target + 0xB0, goal)
                write(subject + 0xF0, 1)
                write(subject + 0x110, source)
                if absent:
                    ptr = word(ARRAY + absent*4)
                    write(ARRAY + absent*4, 0)
                run(0x1395EC, 0x1395FC, s2=subject, s3=subject + 0xF0)
                copied = bytes(cpu.mem_read(subject + 0x130, 0x30))
                visited_cells.clear()
                run(0x1395FC, 0x139624)
                assert visited_cells == path and get("v0") == int(not absent)
                call(0x213988, a0=subject)
                assert word(0x38CED4) == word(subject + 0x150) == (source if absent else dest)
                if absent:
                    assert bytes(cpu.mem_read(subject + 0x130, 0x30)) == copied
                    write(ARRAY + absent*4, ptr)
                else:
                    assert bytes(cpu.mem_read(subject + 0x140, 16)) == goal
            cpu.hook_del(watch)
            print("One camera movement crossed 361–360–359 in both directions; missing cells preserved the starting tracker")
            # Axis-aligned fixture for exactly representable distances and two
            # intersected quads at distinct depths. Movement and VU tests are original.
            fixture = 0xCAB000
            cells = (7002, 7001, 7000)
            cell_a, cell_b, cell_c = (fixture + i*0x20 for i in range(3))
            near, far, back = (fixture + 0x100 + i*0x50 for i in range(3))
            hit = fixture + 0x200
            for i, obj in zip(cells, (cell_a, cell_b, cell_c)):
                assert word(ARRAY + i*4) == 0
                write(obj, i)
                write(obj + 4, 0)
                write(ARRAY + i*4, obj)
            for portal, x, dest in [(near, 2, cells[1]), (far, 0, cells[2]), (back, 1, cells[0])]:
                write(portal + 4, dest)
                write(portal + 0xC, 0)
                for j, (y, z) in enumerate([(-4, -4), (4, -4), (4, 4), (-4, 4)]):
                    cpu.mem_write(portal + 0x10 + j*16, struct.pack("<4f", x, y, z, 1))

            def inspect_hit(start_x, end_x, first, second, chosen, normal_x=1):
                write(cell_a + 4, first)
                write(first + 0xC, second)
                if second:
                    write(second + 0xC, 0)
                cpu.mem_write(points, struct.pack("<4f", start_x, 0, 0, 1))
                cpu.mem_write(points + 16, struct.pack("<4f", end_x, 0, 0, 1))
                call(0x206410, a0=points, a1=points + 16, a2=cell_a, a3=hit)
                assert word(hit) == int(bool(chosen)) and word(hit + 8) == chosen
                other = word(ARRAY + word(chosen + 4)*4) if chosen else cell_a
                assert get("v0") == word(hit + 4) == other
                if chosen:
                    assert abs(xyz(hit + 16)[0] - (xyz(chosen + 0x10)[0] - normal_x*0.1)) < 0.00001

            inspect_hit(4, -1, far, near, far)
            inspect_hit(4, -1, near, far, near)
            for start_x, end_x, chosen in [(1, 0, 0), (0, 0, 0), (0, -1/32, far),
                                           (1/32, -1/32, far), (-1/32, 1/32, 0), (-1/32, 0, 0)]:
                inspect_hit(start_x, end_x, far, 0, chosen)

            # Reversing the vertex winding reverses which crossing direction
            # qualifies. Restore it for the revisit control below.
            quad = bytes(cpu.mem_read(far + 0x10, 64))
            cpu.mem_write(far + 0x10, b"".join(quad[j:j+16] for j in (48, 32, 16, 0)))
            inspect_hit(-1/32, 1/32, far, 0, far, normal_x=-1)
            inspect_hit(-1, 0, far, 0, 0, normal_x=-1)
            cpu.mem_write(far + 0x10, quad)
            # A missing first neighbor still reports the hit and returns zero.
            write(ARRAY + cells[2]*4, 0)
            inspect_hit(4, -1, far, near, far)
            write(ARRAY + cells[2]*4, cell_c)

            # Re-enter the first cell through another directed plane. The near
            # plane is now behind the advancing segment, so the far one wins.
            write(cell_a + 4, near)
            write(near + 0xC, far)
            write(cell_b + 4, back)
            cpu.mem_write(points, struct.pack("<4f", 4, 0, 0, 1))
            cpu.mem_write(points + 16, struct.pack("<4f", -1, 0, 0, 1))
            call(0x1C1FB8, a0=probe, a1=points, a2=cells[0])
            visited_planes = []
            def note_portal_cell(_uc, _pc, _size, _data):
                visited_planes.append(word(get("a2")))
            trace = cpu.hook_add(UC_HOOK_CODE, note_portal_cell, begin=0x206410, end=0x206410)
            call(0x1C20B8, a0=probe, a1=probe, a2=points + 16)
            cpu.hook_del(trace)
            assert get("v0") == 1 and word(probe + 0x20) == cells[2]
            assert visited_planes == [cells[0], cells[1], cells[0], cells[2]]
            for i in cells:
                write(ARRAY + i*4, 0)
            print("Portal traversal selected the first qualifying plane and revisited a cell through a different plane")
            # Same-side and outside-the-quad segments must keep the source cell.
            edge = delta(corners[1], corners[0])
            cases = ((360, 361, 1, 0, -4), (361, 360, -1, 0, -4),
                     (360, 360, 1, 0, 2), (360, 360, 1, 1, -4))
            for source, dest, sign, edge_shift, end_distance in cases:
                midpoint = tuple(c + edge_shift*e for c, e in zip(center, edge))
                begin = tuple(c + sign*4*n for c, n in zip(midpoint, unit))
                end = tuple(c + sign*end_distance*n for c, n in zip(midpoint, unit))
                start_vec = struct.pack("<4f", *begin, 1)
                end_vec = struct.pack("<4f", *end, 1)
                cpu.mem_write(target + 0xB0, end_vec)
                write(subject + 0xF0, 1)
                write(subject + 0x110, source)
                cpu.mem_write(subject + 0x100, start_vec)
                run(0x1395EC, 0x1395FC, s2=subject, s3=subject + 0xF0)
                assert word(subject + 0x150) == source and word(subject + 0x154) == 0x3C8DE8
                call(0x213988, a0=subject)
                assert word(0x38CED4) == source
                run(0x1395FC, 0x139624, s2=subject, s0=subject + 0x130)
                assert word(subject + 0x150) == dest and word(subject + 0x110) == source
                assert bytes(cpu.mem_read(subject + 0x140, 16)) == end_vec
                call(0x213988, a0=subject)
                assert word(0x38CED4) == dest
                if source != dest:
                    neighbor_slot = ARRAY + dest*4
                    resident = word(neighbor_slot)
                    write(neighbor_slot, 0)
                    # Restart with the original source position and ID. A portal
                    # hit with an absent neighbor must preserve the copied tracker.
                    run(0x1395EC, 0x1395FC, s2=subject, s3=subject + 0xF0)
                    unchanged = bytes(cpu.mem_read(subject + 0x130, 0x30))
                    call(0x1C20B8, a0=subject + 0x130, a1=subject + 0x130, a2=target + 0xB0)
                    assert get("v0") == 0 and bytes(cpu.mem_read(subject + 0x130, 0x30)) == unchanged
                    call(0x213988, a0=subject)
                    assert word(0x38CED4) == source
                    write(neighbor_slot, resident)
                    call(0x1C20B8, a0=subject + 0x130, a1=subject + 0x130, a2=target + 0xB0)
                    assert get("v0") == 1 and word(subject + 0x150) == dest
                    prior_ram = bytes(cpu.mem_read(0x100000, 0xD00000))
                    prior_cpu = cpu.context_save()
                    prior_lanes = high_lanes.copy()
                    cpu.mem_write(subject + 0x120, struct.pack("<4f", begin[0] + 16, *begin[1:], 1))
                    write(0x3A442C, 1)
                    write(0x3A4330, 2)
                    write(0x3AE33C, 1)
                    write(0x3A9A00, 2)
                    run(0x2710E0, 0x26F1E0, ra=RETURN)
                    assert get("a0") == 1 and get("a1") == dest
                    if dest == 360:
                        reverse_args = {r: get(r) for r in ("a0", "a1", "a2", "a3", "t0")}
                        reverse_heading = cpu.reg_read(reg.UC_MIPS_REG_F12)
                    assert word(0x3A4330) == 3
                    cpu.mem_write(0x100000, prior_ram)
                    cpu.context_restore(prior_cpu)
                    high_lanes[:] = prior_lanes
            # Registered camera ticks with a supplied transition keyframe at each
            # side of the seam. Poison the render pose before every tick.
            for source, destination, direction in ((360, 361, 1), (361, 360, -1)):
                start = tuple(c + direction*4*n for c, n in zip(center, unit))
                end = tuple(c - direction*4*n for c, n in zip(center, unit))
                write(subject + 0x10, 1)
                write(subject + 0x30, source)
                cpu.mem_write(subject + 0x20, struct.pack("<4f", *start, 1))
                cpu.mem_write(subject + 0x300, struct.pack("<3f", *end))
                cpu.mem_write(subject + 0x30C, struct.pack("<3f", end[0] + 16, *end[1:]))
                cpu.mem_write(subject + 0xE0, struct.pack("<4f", start[0] + 16, *start[1:], 1))
                write(subject + 0x2C0, 1)
                write(subject + 0x464, 100)
                write(subject + 0x46C, 0x3F800000)
                write(0x3741FC, 0)
                for elapsed, expected_id in ((0, destination), (0.25, destination), (0.75, source), (1.25, source)):
                    weight = min(elapsed, 1)
                    expected_position = tuple(x*weight + y*(1 - weight) for x, y in zip(start, end))
                    cpu.mem_write(subject + 0x468, struct.pack("<f", elapsed))
                    cpu.mem_write(target + 0xB0, bytes(16))
                    call(0x29A4C8, a0=0)
                    assert all(abs(x - y) < 0.004 for x, y in zip(xyz(target + 0xB0), expected_position))
                    assert word(subject + 0x30) == source and word(subject + 0x110) == source
                    call(0x213988, a0=subject)
                    assert word(subject + 0x150) == word(0x38CED4) == expected_id
            # State-6 spawn fragments: owner -> character -> subject source tracker.
            actor, tracker = 0xCA3000, 0xCA5000
            write(context + 0x10, actor)
            write(actor + 0x288, tracker)
            for offset in (tracker + 0x24, subject + 0x34, subject + 0x114):
                write(offset, 0x3C8DE8)
            # Actor waypoint consumption first seeds actor+0xe8 and then writes
            # the traced cell in a branch delay slot for both queue lengths.
            run(0x17E648, 0x29DE98, a0=1, a1=0xFFFF, sp=STACK, ra=RETURN)
            assert word(0x368FF4) == 2500
            for source, destination, direction in ((360, 361, 1), (361, 360, -1)):
                origin = tuple(c + direction*4*n for c, n in zip(center, unit))
                axis = max(range(3), key=lambda k: abs(unit[k]))
                start_ground = (origin[0], origin[1] - 75, origin[2])
                for count, distance, accepted in ((1, 12, True), (2, 49, True),
                                                   (2, 50, False), (1, 51, False)):
                    goal = list(origin)
                    goal[axis] -= math.copysign(distance, direction*unit[axis])
                    end_ground = (goal[0], goal[1] - 75, goal[2])
                    write(actor + 0x54, 1)
                    write(actor + 0xE8, 0xFFFFFFFF)
                    write(actor + 0x860, count)
                    write(actor + 0x864, count)
                    cpu.mem_write(actor + 0x540, struct.pack("<4f", *start_ground, source))
                    cpu.mem_write(actor + 0x550, struct.pack("<4f", *end_ground, destination))
                    cpu.mem_write(actor + 0x330, struct.pack("<4f", *end_ground, 1))
                    write(actor + 0x74, 1)
                    write(actor + 0x6C, 0)
                    run(0x1B19D8, 0x1B1A54, a0=actor, sp=STACK, ra=RETURN)
                    run(0x1B25C4, 0x1B26EC)
                    if accepted:
                        assert word(actor + 0xE8) == word(tracker + 0x20) == destination
                        assert all(abs(x - y) < 0.004 for x, y in zip(xyz(tracker + 0x10), goal))
                        # Camera mode entry obtains the actor and transform from
                        # gameplay context. Poison the mirror ID to distinguish
                        # reading the actor tracker from reading actor+0xe8.
                        mode, transform = 0xC99000, 0xC9A000
                        write(actor + 0x2C, transform)
                        cpu.mem_write(transform + 0xA0, struct.pack("<4f", *goal, 1))
                        write(actor + 0xE8, source)
                        run(0x143650, 0x143760, a0=mode, a1=subject, a2=1, sp=STACK, ra=RETURN)
                        assert word(mode + 0x64) == actor
                        assert word(subject + 0x30) == word(subject + 0x110) == destination
                        assert word(actor + 0xE8) == source
                        put(sp=STACK)
                        write(subject + 0x2C0, 0)
                        cpu.mem_write(subject + 0xE0, struct.pack("<4f", goal[0] + 16, *goal[1:], 1))
                        call(0x29A4C8, a0=0)
                        call(0x213988, a0=subject)
                        assert word(subject + 0x150) == word(0x38CED4) == destination
                        write(actor + 0xE8, destination)
                        if count == 2:
                            assert cpu.mem_read(actor + 0x540, 16) == cpu.mem_read(actor + 0x550, 16)
                    else:
                        assert word(actor + 0xE8) == 0xFFFFFFFF
                    assert word(actor + 0x860) == word(actor + 0x864) == count - int(accepted)
            put(sp=STACK)
            # Four independent callers test movement on a temporary tracker
            # copied from actor+0x1cc's embedded tracker, then set both actor IDs.
            attachment = 0xC9B000
            write(attachment + 0x30 + 0x24, 0x3C8DE8)
            write(actor + 0x1CC, attachment)
            start = tuple(c + 4*n for c, n in zip(center, unit))
            end = tuple(c - 4*n for c, n in zip(center, unit))
            cpu.mem_write(points, struct.pack("<4f", *start, 1))
            cpu.mem_write(points + 16, struct.pack("<4f", *end, 1))
            call(0x1C1FB8, a0=attachment + 0x30, a1=points, a2=360)
            for pc, stop_pc, registers, goal_offset in (
                (0x16D1A8, 0x16D200, dict(s0=STACK+0x50, s1=STACK+0x40, s3=actor, s5=points), 0x40),
                (0x16F2B8, 0x16F310, dict(s1=STACK+0x20, s4=actor), 0),
                (0x1707EC, 0x170844, dict(s1=STACK+0x10, s2=actor), 0),
                (0x18A43C, 0x18A480, dict(s0=STACK+0x10, s2=actor), 0),
            ):
                for available in (True, False):
                    slot_addr = ARRAY + 361*4
                    neighbor = word(slot_addr)
                    if not available:
                        write(slot_addr, 0)
                    # Three callers add 75 to the supplied ground position.
                    y = end[1] if pc == 0x18A43C else end[1] - 75
                    cpu.mem_write(STACK + goal_offset, struct.pack("<4f", end[0], y, end[2], 1))
                    run(pc, stop_pc, sp=STACK, **registers)
                    selected = 361 if available else 0
                    assert word(actor + 0xE8) == word(actor + 0xEC) == selected
                    assert word(tracker + 0x20) == selected and word(attachment + 0x50) == 360
                    write(slot_addr, neighbor)
            # A different caller leaves the primary ID at its source. The
            # secondary ID reflects a successful move or falls back to primary.
            write(actor + 0x1CC, 0)
            call(0x1C1FB8, a0=tracker, a1=points, a2=360)
            cpu.mem_write(actor + 0x350, struct.pack("<f", end[0]))
            for available in (True, False):
                neighbor = word(ARRAY + 361*4)
                if not available:
                    write(ARRAY + 361*4, 0)
                write(STACK + 0xEC, points + 16)
                run(0x168474, 0x1684E4, fp=actor, sp=STACK)
                assert word(actor + 0xE8) == word(tracker + 0x20) == 360
                assert word(actor + 0xEC) == (361 if available else 360)
                write(ARRAY + 361*4, neighbor)
            put(sp=STACK)
            def replay_spawn(ident):
                origin_y = xyz(owner + 0xB0)[1]
                actor_y, subject_y = (struct.unpack("<f", struct.pack("<f", origin_y + height))[0]
                                      for height in (75, 300))
                run(0x2991A8, 0x196AD8)
                assert get("s4") == actor and get("s5") == owner + 0xB0 and get("s6") == ident
                # Skip orientation normalization and two transform notifications.
                run(0x196B5C, 0x196B68)
                assert word(actor + 0xE8) == word(actor + 0xEC) == ident
                run(0x196C10, 0x196C44)
                assert word(tracker + 0x20) == ident and xyz(tracker + 0x10)[1] == actor_y
                put(sp=STACK)
                run(0x299278, 0x2992B8, s6=0x3B0000, s2=STACK + 0x10, fp=0x3B0000)
                assert xyz(STACK + 0x10)[1] == subject_y
                assert word(subject + 0x1B0) == default_mode
                assert word(subject + 0x150) == 0xFFFFFFFF and word(subject + 0x130) == 0
                run(0x2992B8, 0x2992F8)
                assert word(subject + 0x30) == word(subject + 0x110) == ident
                assert xyz(subject + 0x100)[1] == subject_y
                # Equal endpoints exercise the stationary direction branch.
                cpu.mem_write(subject + 0x120, bytes(cpu.mem_read(subject + 0x100, 16)))
                run(0x1394D0, 0x1395FC, s2=subject, s3=subject + 0xF0,
                    s5=subject + 0x100, s6=subject + 0x10, s7=0x3B0000)
                call(0x213988, a0=subject)
                assert word(0x38CED4) == ident

            # Verify actual US disc startup records before using controlled IDs.
            chunk = 0xCA6000
            mission_cases = (
                (10, [(0, 3326), (1, 3326)]),
                (11, [(0, 3940)]),
            )
            # The cutscene and mission inputs below are separate fixtures. Verify
            # the flag producer on real cutscene headers before testing its consumer.
            cutscene = 0xC90000
            with iso.open("rb") as disc:
                leaf_pos = 0
                camera_headers = {}
                while True:
                    name = header.find(b"xmlpack", leaf_pos)
                    if name < 0:
                        break
                    leaf_pos = name + 7
                    pack_sector = int.from_bytes(header[name - 15:name - 12], "little")
                    size_bytes, expected_sum = struct.unpack_from("<II", header, name - 8)
                    assert 0 < size_bytes < 0x400000 and size_bytes % 4 == 0
                    disc.seek(PACK + pack_sector*2048)
                    pack = disc.read(size_bytes)
                    assert reduce(xor, (v for v, in struct.iter_unpack("<I", pack)), size_bytes) == expected_sum
                    offset = 0
                    while offset + 16 <= len(pack):
                        tag, length, _ = struct.unpack_from("<8sII", pack, offset)
                        if tag == b"CAM_DAT\0":
                            break
                        offset += 16 + length
                    assert tag == b"CAM_DAT\0" and length == 32
                    cpu.mem_write(chunk, pack[offset:offset + 16 + length])
                    run(0x27DCA8, 0x27E1C4, s3=chunk, s6=cutscene)
                    duration = struct.unpack_from("<f", pack, offset + 28)[0]
                    assert word(cutscene + 0x1478) == word(chunk + 28)
                    assert word(0x3A5ECC) == 0x3F000000
                    run(0x27E508, 0x26C788, a0=cutscene, ra=RETURN)
                    put(sp=STACK)
                    write(0x392538, 0)
                    for shift, expected_flag in ((-1, 0), (1, 1), (-1, 1)):
                        millis = (duration - 0.5)*1000 + shift
                        cpu.mem_write(0x3A5EF8, struct.pack("<f", millis))
                        run(0x27EF64, 0x27EF84)
                        run(0x27F6E4, 0x27F714, s3=cutscene)
                        assert word(0x392538) == word(0x38D364) == expected_flag
                    if duration == 129:
                        write(0x38D364, 0)
                        cpu.mem_write(0x3A5EF8, struct.pack("<f", 128500))
                        run(0x27EF64, 0x27EF84)
                        run(0x27F6E4, 0x27F714, s3=cutscene)
                        assert word(0x38D364) == 1
                        # Run the fixed-rate playback driver with two active or
                        # held updates. Capture the time passed to the cutscene.
                        write(cutscene + 0x8F0, 1)
                        write(cutscene + 0x1264, 1)
                        write(cutscene + 0x1268, 1)
                        write(0x3A5F0C, 1)
                        cpu.mem_write(0x3A5F10, struct.pack("<f", 60))
                        for hold in (0, 1):
                            write(0x3A5F40, hold)
                            write(0x38D364, 0)
                            cpu.mem_write(cutscene + 0x1260, struct.pack("<f", 128480))
                            for step in (1, 2):
                                prior_time = word(cutscene + 0x1260)
                                run(0x27A138, 0x27EDC0, a0=cutscene, sp=STACK, ra=RETURN)
                                now = struct.unpack("<f", cpu.mem_read(0x3A5EF8, 4))[0]
                                expected_ms = 128480 if hold else (128496.6640625, 128513.328125)[step - 1]
                                assert now == expected_ms
                                run(0x27EF64, 0x27EF84)
                                run(0x27F6E4, 0x27F714, s3=cutscene)
                                assert word(0x38D364) == int(not hold and step == 2)
                                # Resume after the update, with nonzero return.
                                run(0x27A294, 0x27A394, v0=1)
                                assert word(0x3A5EF8) == prior_time
                                assert struct.unpack("<f", cpu.mem_read(cutscene + 0x1260, 4))[0] == now
                                put(sp=STACK)
                    assert pack_sector not in camera_headers
                    camera_headers[pack_sector] = (pack[offset:offset + 48], size_bytes, expected_sum)
                assert len(camera_headers) == 37
                print("Verified transition flag timing on 37 disc cutscene headers")
            with iso.open("rb") as disc:
                def deliver_startup_group(desc):
                    reply, sector, length, buffer, checksum = (word(desc+n) for n in (0x60, 0x64, 0x68, 0x6C, 0x70))
                    disc.seek(PACK + sector * 2048)
                    payload = disc.read(length)
                    if pfs_iop:
                        worker.deliver(desc, reply)
                    else:
                        cpu.mem_write(buffer, payload)
                        write(reply + 0x40, 0)
                        write(reply + 0x44, 0)
                    verified = len(checksum_passes)
                    call(0x2A1F60)
                    assert checksum_passes[verified:] == [(checksum, checksum)]
                    assert bytes(cpu.mem_read(buffer, length)) == payload
                    return payload

                for mission_number, expected_spawns in mission_cases:
                    # Follow the campaign table from the preceding cutscene slot.
                    campaign = 0x3A9A00
                    row, slot, mark = (9, 2, 7) if mission_number == 10 else (11, 0, 8)
                    write(campaign + 0xC, row)
                    write(campaign + 0x10, slot)
                    write(campaign + 0x14, 0)
                    run(0x297024, 0x2970C0, sp=STACK)
                    assert word(0x3AB25C) == 0x298018 and word(campaign + 0x18) == mark + 1
                    run(0x2983B4, 0x27DBE0, s0=0x3B0000, s1=0x3B0000, s4=0x3B0000, v0=cutscene)
                    cut_path = string(get("a1"))
                    assert cut_path == f"cutseq/mark{mark}/xmlpack.bin".encode()
                    call(0x2A0F18, a0=get("a1"), a1=0)
                    cam_data, cam_size, cam_checksum = camera_headers[get("v0")]
                    assert word(0x3ACEE4) == cam_size and word(0x3ACEE8) == cam_checksum
                    cpu.mem_write(chunk, cam_data)
                    run(0x27DCA8, 0x27E1C4, s3=chunk, s6=cutscene)
                    assert word(cutscene + 0x1478) == word(chunk + 28)
                    call(0x290690, a0=campaign)
                    run(0x297024, 0x2970C0, sp=STACK)
                    assert word(0x3AB25C) == 0x2970D8
                    prior_sends = len(sends)
                    put(sp=STACK)
                    run(0x29618C, 0x2961AC)
                    assert string(STACK) == f"missions/{mission_number}.bin".encode()
                    run(0x2961AC, 0x2961CC)
                    assert get("v0") == 1 and len(sends) == prior_sends + 1
                    print("Campaign", row, slot, cut_path.decode(), "precedes mission", mission_number)
                    mission_desc, message_size = sends[-1]
                    assert message_size == 0x70
                    mission_reply = word(mission_desc + 0x60)
                    mission_sector = word(0x3ACEE0)
                    mission_size = word(0x3ACEE4)
                    mission_checksum = word(0x3ACEE8)
                    assert mission_sector and 0 < mission_size < 0x20000
                    disc.seek(PACK + mission_sector * 2048)
                    mission = disc.read(mission_size)
                    assert reduce(xor, (v for v, in struct.iter_unpack("<I", mission)), mission_size) == mission_checksum
                    mission_buffer = word(mission_desc + 0x6C)
                    assert mission_buffer == 0xCB0000
                    assert word(mission_desc + 0x74) == 0x271E20 and word(mission_desc + 0x78) == owner
                    if pfs_iop:
                        worker.deliver(mission_desc, mission_reply)
                    else:
                        cpu.mem_write(mission_buffer, mission)
                        write(mission_reply + 0x40, 0)
                        write(mission_reply + 0x44, 0)
                    call(0x2A1F60)
                    assert checksum_passes[-1] == (mission_checksum, mission_checksum)
                    assert word(owner + 0x98) == mission_buffer and word(owner + 0xA0) == mission_size
                    assert bytes(cpu.mem_read(mission_buffer, mission_size)) == mission
                    # Enter with the callback's whole-file pointer and byte count.
                    run(0x299610, 0x2738F8, s0=0x3B0000)
                    for ordinal, (index, expected_cell) in enumerate(expected_spawns):
                        if ordinal:
                            run(0x274188, 0x2738F8)
                        spawn = get("s5")
                        assert mission_buffer <= spawn <= mission_buffer + mission_size - 0x80
                        assert bytes(cpu.mem_read(spawn, 8)) == b"startup\0" and word(spawn + 0xC) == index
                        run(0x2738F8, 0x274188)
                        owner_slot = owner + 0xB0 + index*0x70
                        assert bytes(cpu.mem_read(owner_slot, 0x70)) == bytes(cpu.mem_read(spawn + 0x10, 0x70))
                        assert word(owner_slot + 0x68) == expected_cell
                    put(sp=STACK)
                    # Give the real startup owner to the normal state-4 update.
                    startup_ram = bytes(cpu.mem_read(0x100000, 0xD00000))
                    startup_cpu = cpu.context_save()
                    startup_lanes = high_lanes.copy()
                    prior_request = dict(request)
                    before_startup = len(sends)
                    write(0x3A9A14, 0x23)
                    write(0x3AE33C, 1)
                    write(0x3AAF68, 4)
                    write(0x3AAF6C, 0)
                    call(0x2970D8, a0=0)
                    current_cell = word(owner + 0x118)
                    assert word(0x3A4348) == current_cell == expected_spawns[0][1]
                    assert len(sends) == before_startup
                    call(0x2970D8, a0=0)
                    group_offset = map_cells + (current_cell - word(map_base + 4))*10 + 4
                    expected_group = int.from_bytes(cpu.mem_read(group_offset, 2), "little")
                    print("Mission", mission_number, "cell", current_cell, "map group", expected_group, "request", request["path"])
                    assert len(sends) == before_startup + 1
                    assert request["path"] == f"bigfiles\\{expected_group}.big"
                    group_desc, message_size = sends[-1]
                    group_size = word(group_desc + 0x68)
                    group_buffer = word(group_desc + 0x6C)
                    group_slot = request["user"]
                    assert message_size == 0x70 and word(group_desc + 0x78) == group_slot
                    assert group_slot == SLOT and group_buffer == BUFFER
                    assert word(group_slot + 4) == 4 and word(ARRAY + 360*4) == 0
                    startup_entry = ARRAY + current_cell * 4
                    assert word(startup_entry) == 0
                    group_payload = deliver_startup_group(group_desc)
                    assert word(group_slot + 4) == 5 and word(group_slot + 0xC) == group_buffer
                    assert word(startup_entry) == 0
                    run(0x2701E8, 0x27032C, s1=group_slot, s6=1)
                    assert word(group_slot + 4) == 6 and word(group_slot + 0x18) == group_size
                    assert word(startup_entry) == 0
                    active_payload = group_payload
                    observed = (publications, allocated, models, instance_counts, first_cell_model_counts)
                    lengths = [len(seq) for seq in observed]
                    prior_pool, prior_copies = pool_backing, transform_copies
                    cell_order, pos = [], 0
                    while pos < group_size:
                        tag, length, cell = struct.unpack_from("<8sII", group_payload, pos)
                        if tag == b"fileEnd\0":
                            cell_order.append(cell)
                        pos += length + 16
                    assert pos == group_size and current_cell in cell_order
                    if expected_group == 171:
                        assert 4802 in cell_order
                        empty_probe, segment, hit = 0xCAB800, 0xCAB840, 0xCAB880
                        write(empty_probe + 0x24, 0x3C8DE8)
                        cpu.mem_write(segment, struct.pack("<4f", 304128, 0, 83840, 1))
                        cpu.mem_write(segment + 16, struct.pack("<4f", 305128, 0, 83840, 1))
                        def move_in_4802(obj):
                            call(0x206688, a0=4802)
                            assert get("v0") == word(ARRAY + 4802*4) == obj
                            cpu.mem_write(hit, b"\xA5"*12)
                            call(0x206410, a0=segment, a1=segment + 16, a2=obj, a3=hit)
                            assert get("v0") == word(hit + 4) == obj
                            assert word(hit) == word(hit + 8) == 0
                            call(0x1C1FB8, a0=empty_probe, a1=segment, a2=4802)
                            before_move = bytes(cpu.mem_read(empty_probe, 0x30))
                            call(0x1C20B8, a0=empty_probe, a1=empty_probe, a2=segment + 16)
                            assert get("v0") == int(bool(obj)) and word(empty_probe + 0x20) == 4802
                            if obj:
                                assert xyz(empty_probe + 0x10) == xyz(segment + 16)
                            else:
                                assert bytes(cpu.mem_read(empty_probe, 0x30)) == before_move

                        move_in_4802(0)
                        cleared_heads = set()
                        def check_portal_constructor(_uc, pc, _size, _data):
                            obj = get("a0")
                            if pc == 0x205350:
                                write(obj + 4, 0xDEADBEEF)
                            elif pc == 0x2053A4:
                                assert word(obj + 4) == 0
                                cleared_heads.add(obj)
                        watch = cpu.hook_add(UC_HOOK_CODE, check_portal_constructor, begin=0x205350, end=0x2053A4)
                    # The campaign phase-4 caller uses the same startup owner. Replay its
                    # lookup after the scheduler boundary, preserving this parser's tick.
                    def campaign_lookup(expected_end):
                        regs = cpu.context_save()
                        run(0x29911C, 0x2960F8, sp=STACK - 0x1000, s2=0x3B0000)
                        assert get("s1") == current_cell
                        run(0x296100, expected_end)
                        if expected_end == 0x2AEF40:
                            assert get("a0") == 0 and get("ra") == 0x299138
                        cpu.context_restore(regs)

                    # Isolate the selector's final ready store, which runs
                    # before the parser tick and the campaign's cell lookup.
                    pending_fields = (0x3A4334, 0x3A4338, 0x3A4358)
                    pending_values = [word(addr) for addr in pending_fields]
                    pending_regs = cpu.context_save()
                    for pending, next_mode in (
                            ((0, 0, 0), 2), ((1, 0, 0), 1), ((0, -1, 0), 1), ((0, 0, 1), 1)):
                        for addr, value in zip(pending_fields, pending):
                            write(addr, value)
                        write(0x3A4330, 1)
                        run(0x271600, 0x27161C, v0=pending[0], s3=0x3A0000, s6=0x3A0000, s7=0x3A0000)
                        assert word(0x3A4330) == next_mode
                    for addr, value in zip(pending_fields, pending_values):
                        write(addr, value)
                    write(0x3A4330, 1)
                    cpu.context_restore(pending_regs)

                    assert word(0x3AAF00) == 1
                    campaign_lookup(0x2994D8)
                    first_update = {10: 1, 11: 3}[mission_number]
                    for offset in range(0, len(cell_order), 2):
                        run(0x2701E8, 0x270330, s1=group_slot, s6=1)
                        assert publications[lengths[0]:] == cell_order[:offset + 2]
                        update = offset // 2 + 1
                        assert bool(word(startup_entry)) == (update >= first_update)
                        if update == first_update:
                            assert word(group_slot + 4) == 6 and word(0x3AE33C) == 1
                            assert word(0x3A4330) == 1
                            if mission_ready == mission_number:
                                # An isolated continuation from the first publication. Keep additional
                                # BIG, texture group and scene allocations clear of fixture storage.
                                arena = 0x1000000
                                cpu.mem_map(arena, 0x1800000)
                                write(0x3A44B4, arena)
                                write(0x3A44B8, arena + 0x1000000)
                                pool_backing, pool_limit = arena + 0x800000, arena + 0x1000000
                                call(0x2A5B08, a0=0x3ADD70)  # original pending texture list constructor
                                slot_files = {group_slot: (group_payload, group_buffer)}

                                def select_parser_payload(_uc, _pc, _size, _user):
                                    nonlocal active_payload, active_buffer
                                    slot = get("s1")
                                    if slot in slot_files:
                                        active_payload, active_buffer = slot_files[slot]

                                cpu.hook_add(UC_HOOK_CODE, select_parser_payload, begin=0x2701E8, end=0x2701E8)
                                # The caller enters the real scheduler on every tick. Service each
                                # completed submission before the next tick in this replay schedule.
                                expected_files = (
                                    (99, 98, 102, 92, 173, 693, 691, 1541, 690, 694, 667, 692, 1772)
                                    if mission_number == 10 else
                                    (180, 58, 55, 204, 170, 855, 1129, 375, 1749, 376, 372, 374, 1074)
                                )
                                for tick in range(len(expected_files) + 1):
                                    assert word(0x3A4330) == 1 and word(0x3A4348) == current_cell
                                    before_tick = len(sends)
                                    run(0x29911C, 0x296114, sp=STACK-0x1000, s2=0x3B0000)
                                    assert get("v0") == word(startup_entry) and get("v0") != 0
                                    run(0x296114, 0x299128)
                                    if tick == len(expected_files):
                                        assert get("v0") == 1 and len(sends) == before_tick
                                        assert word(0x3A4330) == 2 and word(0x3AAF00) == 0
                                        assert word(group_slot + 4) == (6 if mission_number == 10 else 9)
                                        run(0x299128, 0x2AEF40)
                                        assert get("a0") == 0 and get("ra") == 0x299138
                                        print(f"Mission {mission_number} reached phase-4 readiness on tick {tick+1}, "
                                              f"startup group state {word(group_slot+4)}")
                                        return
                                    assert get("v0") == 0 and word(0x3A4330) == 1
                                    run(0x299128, 0x2994D8)
                                    assert len(sends) == before_tick + 1
                                    desc, size = sends[-1]
                                    callback, slot = word(desc + 0x74), word(desc + 0x78)
                                    assert size == 0x70 and callback == (0x26DEB8 if tick < 5 else 0x26DE80)
                                    assert word(slot + 4) == 4 and word(slot) & 0xFFFF == expected_files[tick]
                                    payload = deliver_startup_group(desc)
                                    assert word(slot + 4) == 5
                                    if callback == 0x26DEB8:
                                        slot_files[slot] = (payload, word(desc + 0x6C))
                            campaign_lookup(0x2994D8)
                            # With mode 2 as a control, the same live cell passes the gate.
                            write(0x3A4330, 2)
                            campaign_lookup(0x2AEF40)
                            assert word(0x3AAF00) == 0
                            write(0x3A4330, 1)
                            write(0x3AAF00, 1)
                    assert word(group_slot + 4) == 9 and word(group_slot + 0x18) == 0
                    for cell in cell_order:
                        call(0x206688, a0=cell)
                        assert get("v0") and word(get("v0")) == cell
                    if expected_group == 171:
                        cpu.hook_del(watch)
                        obj = word(ARRAY + 4802*4)
                        assert obj in cleared_heads and word(obj) == 4802 and word(obj + 4) == 0
                        assert word(obj + 8) and word(obj + 0xC) and string(word(obj + 0x18)) == b"vcoll02"
                        move_in_4802(obj)
                        print("Mission 11 published portal-less cell 4802; the same tracker move now succeeds")
                    replay_spawn(current_cell)
                    write(subject + 0x2C0, 0)
                    point = xyz(subject + 0x100)
                    cpu.mem_write(subject + 0xE0, struct.pack("<4f", point[0] + 16, point[1], point[2], 1))
                    call(0x29A4C8, a0=0)
                    assert xyz(target + 0xB0) == point
                    call(0x213988, a0=subject)
                    assert word(0x38CED4) == current_cell
                    pos = 0
                    while pos < len(mission):
                        tag, payload_size, index = struct.unpack_from("<8sII", mission, pos)
                        if tag == b"transit\0":
                            break
                        pos += payload_size + 16
                    assert pos < len(mission)
                    record = mission[pos:pos + 16 + payload_size]
                    expected_sizes = {10: (3552, 3541), 11: (5296, 5281)}
                    assert (payload_size, index) == expected_sizes[mission_number]
                    payload = record[16:16 + index]
                    assert payload[:4] == b"MTN9"
                    # MTN9 has one mask byte followed by the selected fields.
                    # Position is first when present and otherwise carries forward.
                    field_sizes = ((1, 12), (32, 12), (4, 16), (8, 4),
                                   (16, 4), (2, 8), (128, 4))
                    cursor, positions, position = 4, [], None
                    fov_samples, sample_fov = [], None
                    while cursor < index:
                        mask = payload[cursor]
                        cursor += 1
                        for bit, width in field_sizes:
                            if mask & bit:
                                if bit == 1:
                                    position = struct.unpack_from("<3f", payload, cursor)
                                elif bit == 8:
                                    sample_fov = struct.unpack_from("<f", payload, cursor)[0]
                                cursor += width
                        assert position is not None and sample_fov is not None
                        positions.append(position)
                        fov_samples.append(sample_fov)
                    assert cursor == index
                    transit = mission_buffer + pos
                    padding = payload_size - index
                    cpu.mem_write(transit + 16 + index, bytes([0x40]) * padding)
                    run(0x29777C, 0x297790, s5=0x390000, s1=2)
                    assert word(0x38D364) == 0 and word(0x392538) == 2
                    previous = bytes(cpu.mem_read(owner + 0x90, 8))
                    run(0x27412C, 0x274188, a1=0x3A0000, s5=transit, s7=owner)
                    assert bytes(cpu.mem_read(owner + 0x90, 8)) == previous and word(subject + 0x2C0) == 0
                    cpu.mem_write(0x3A5EF8, struct.pack("<f", struct.unpack("<f", cpu.mem_read(cutscene + 0x1478, 4))[0] * 1000))
                    run(0x27EF64, 0x27EF84)
                    run(0x27F6E4, 0x27F714, s3=cutscene)
                    assert word(0x38D364) == 1
                    run(0x27412C, 0x27418C, a1=0x3A0000, s5=transit, s7=owner)
                    assert word(owner + 0x90) == transit + 16 and word(owner + 0x94) == index
                    assert word(subject + 0x2C0) == 1 and word(subject + 0x468) == 0
                    duration = struct.unpack("<f", cpu.mem_read(subject + 0x46C, 4))[0]
                    assert abs(duration - len(positions)/60) < 1e-6
                    if mission_number == 10:
                        # Repeat tick zero from identical RAM, omitting only the
                        # resident source portal that links to the scripted cell.
                        saved = bytes(cpu.mem_read(0x100000, 0xD00000))
                        registers, lanes = cpu.context_save(), high_lanes.copy()
                        link = word(ARRAY + current_cell*4) + 4
                        while word(link) and word(word(link) + 4) != 3327:
                            link = word(link) + 0xC
                        assert word(link)
                        write(link, word(word(link) + 0xC))
                        write(0x3741FC, 0)
                        call(0x29A4C8, a0=0)
                        call(0x213988, a0=subject)
                        blocked_pose = xyz(target + 0xB0)
                        assert word(0x38CED4) == word(tracker + 0x20) == current_cell
                        cpu.mem_write(0x100000, saved)
                        cpu.context_restore(registers)
                        high_lanes[:] = lanes
                    # Tick zero has no elapsed time. Each subsequent tick advances
                    # the original clock by a supplied binary32 step of 1/60 second.
                    for tick in range(len(positions) + 3):
                        cpu.mem_write(0x3741FC, struct.pack("<f", 1/60 if tick else 0))
                        submitted_fov = None
                        call(0x29A4C8, a0=0)
                        elapsed = struct.unpack("<f", cpu.mem_read(subject + 0x468, 4))[0]
                        frame = int(struct.unpack("<f", struct.pack("<f", elapsed * 60))[0])
                        assert word(subject + 0x464) == frame
                        if frame < len(positions):
                            assert xyz(subject + 0x300) == positions[frame]
                            assert word(subject + 0x2C0) == 1
                            assert struct.unpack("<f", cpu.mem_read(subject + 0x328, 4))[0] == fov_samples[frame]
                            active_fov = struct.unpack("<f", cpu.mem_read(subject + 0x1C0, 4))[0]
                            duration = struct.unpack("<f", cpu.mem_read(subject + 0x46C, 4))[0]
                            weight = 0 if word(0x35D848) else min(elapsed, duration) / duration
                            expected_fov = (1-weight)*fov_samples[frame] + weight*active_fov
                            assert submitted_fov is not None and math.isclose(submitted_fov, expected_fov, abs_tol=2e-5)
                        else:
                            assert word(subject + 0x2C0) == 0
                        call(0x213988, a0=subject)
                        actual = word(0x38CED4)
                        assert actual == (3327 if mission_number == 10 and tick < 44 else current_cell)
                        if tick == 0 and mission_number == 10:
                            assert xyz(target + 0xB0) == blocked_pose == positions[0]
                        assert word(tracker + 0x20) == word(subject + 0x30) == current_cell
                        if tick in (0, 44):
                            state = bytes(cpu.mem_read(0x100000, 0xD00000))
                            registers, lanes = cpu.context_save(), high_lanes.copy()
                            write(0x3A442C, 1)
                            write(0x3A4330, 2)
                            write(0x3A9A00, 2)
                            run(0x2710E0, 0x26F1E0, ra=RETURN)
                            assert get("a0") == expected_group and get("a1") == actual
                            # The streamer's live heading uses the active look point.
                            # The disc shot supplies a different look direction here.
                            source, look = xyz(subject + 0x100), xyz(subject + 0x120)
                            shot, aim = xyz(subject + 0x300), xyz(subject + 0x30C)
                            displayed = xyz(target + 0xB0)
                            yaw = struct.unpack("<f", struct.pack("<I", cpu.reg_read(reg.UC_MIPS_REG_F12)))[0]
                            assert math.isclose(yaw, math.atan2(look[2]-source[2], look[0]-source[0]), abs_tol=1e-6)
                            assert abs(yaw - math.atan2(aim[2]-shot[2], aim[0]-shot[0])) > 0.5

                            # Repeat the same tick's selector with only the active
                            # look point rotated from +X to +Z after the camera event.
                            cpu.mem_write(0x100000, state)
                            cpu.context_restore(registers)
                            high_lanes[:] = lanes
                            write(0x3A442C, 1)
                            write(0x3A4330, 2)
                            write(0x3A9A00, 2)
                            cpu.mem_write(subject + 0x120, struct.pack("<3f", source[0], source[1], source[2]+16))
                            run(0x2710E0, 0x26F1E0, ra=RETURN)
                            rotated = struct.unpack("<f", struct.pack("<I", cpu.reg_read(reg.UC_MIPS_REG_F12)))[0]
                            assert math.isclose(rotated, math.pi/2, abs_tol=1e-6)
                            assert get("a0") == expected_group and get("a1") == actual
                            assert (xyz(subject + 0x300), xyz(subject + 0x30C), xyz(target + 0xB0)) == (shot, aim, displayed)
                            cpu.mem_write(0x100000, state)
                            cpu.context_restore(registers)
                            high_lanes[:] = lanes
                    assert word(subject + 0x2C0) == 0
                    # Select each sample explicitly as a second check independent of clock drift.
                    call(0x139668, a0=subject)
                    write(0x3741FC, 0)
                    for frame, position in enumerate(positions):
                        cpu.mem_write(subject + 0x468, struct.pack("<f", (frame + 0.25)/60))
                        call(0x1396F8, a0=subject)
                        assert word(subject + 0x464) == frame
                        assert xyz(subject + 0x300) == position
                    # Each poisoned byte is a valid mask with zero field bytes.
                    write(owner + 0x94, payload_size)
                    call(0x139668, a0=subject)
                    control = struct.unpack("<f", cpu.mem_read(subject + 0x46C, 4))[0]
                    assert abs(control - (len(positions) + padding)/60) < 1e-6
                    write(owner + 0x94, index)
                    call(0x139668, a0=subject)
                    print("Mission", mission_number, "decoded", len(positions), "disc camera positions")
                    print("Published", len(cell_order), "cells from mission group", expected_group)
                    for seq, original_len in zip(observed, lengths):
                        del seq[original_len:]
                    pool_backing, transform_copies = prior_pool, prior_copies
                    active_payload = transfer
                    cpu.mem_write(0x100000, startup_ram)
                    cpu.context_restore(startup_cpu)
                    high_lanes[:] = startup_lanes
                    del sends[before_startup:]
                    request.clear()
                    request.update(prior_request)
                    pos, spawns = 0, []
                    while pos < len(mission):
                        tag, payload_size, index = struct.unpack_from("<8sII", mission, pos)
                        end = pos + 0x10 + payload_size
                        assert end <= len(mission)
                        record = mission[pos:end]
                        pos = end
                        if tag != b"startup\0":
                            continue
                        assert payload_size == 0x70 and index in (0, 1)
                        cpu.mem_write(chunk, record)
                        dest_base = owner + 0xB0 + 0x70*index
                        other_base = owner + 0xB0 + 0x70*(1 - index)
                        prior_other = cpu.mem_read(other_base, 0x70)
                        if index == 0:
                            # Parser prologue clears owner+0x180 inside slot 1.
                            prior_other[0x60:0x64] = bytes(4)
                        call(0x271E20, a0=chunk, a1=len(record), a2=owner)
                        assert word(owner + 0x98) == chunk and word(owner + 0xA0) == len(record)
                        run(0x296204, 0x296224)
                        assert bytes(cpu.mem_read(dest_base, 0x70)) == record[0x10:]
                        assert cpu.mem_read(other_base, 0x70) == prior_other
                        spawns.append((index, word(dest_base + 0x68)))
                    assert spawns == expected_spawns
            print("Disc startup records populated owner cells 3326 and 3940; slot 1 preserved slot 0")
            for ident, owner_flag in ((360, 0), (361, 1)):
                origin = (center[0] + (4 if ident == 360 else -4)*unit[0],
                          2500.0, center[2] + (4 if ident == 360 else -4)*unit[2])
                write(owner + 0x114, owner_flag)
                write(owner + 0x118, ident)
                cpu.mem_write(owner + 0xB0, struct.pack("<4f", *origin, 1))
                replay_spawn(ident)
            print("Startup owner IDs 360 and 361 reached the gameplay reader through character and subject trackers")
            for flag1, id1, flag2, id2 in ((0, 360, 1, 361), (1, 360, 0, 361),
                                            (1, 3940, 1, 361), (1, 360, 1, 3940)):
                write(subject + 0x10, flag1)
                write(subject + 0x30, id1)
                write(subject + 0xF0, flag2)
                write(subject + 0x110, id2)
                write(subject + 0x150, 99)
                run(0x1394D0, 0x13963C, s2=subject, s3=subject + 0xF0,
                    s5=subject + 0x100, s6=subject + 0x10, s7=0x3B0000)
                assert word(subject + 0x150) == 99
            for flag, ident in ((0, 361), (1, 0), (1, 0xFFFFFFFF)):
                write(subject + 0x130, flag)
                write(subject + 0x150, ident)
                call(0x213988, a0=subject)
                assert word(0x38CED4) == 0xFFFFFFFF
            print("Gameplay subject traversed 360 -> 361 and 361 -> 360; published IDs verified")
            # Compare current-cell inputs against the same fully resident group.
            saved_ram = bytes(cpu.mem_read(0x100000, 0xD00000))
            saved_cpu = cpu.context_save()
            saved_request = dict(request)
            saved_lanes = high_lanes.copy()
            before = len(sends)
            # The retail ELF supplies three directed cell pairs. The selector
            # converts each cell to its group through groups.dat before matching.
            filter_cells = [struct.unpack("<II", cpu.mem_read(0x3A4400 + 8*i, 8)) for i in range(3)]
            assert filter_cells == [(3577, 7288), (3579, 7288), (2830, 1318)]
            def cell_group(cell):
                address = map_cells + (cell - word(map_base + 4))*10 + 4
                return int.from_bytes(cpu.mem_read(address, 2), "little")
            filter_groups = [(cell_group(a), cell_group(b)) for a, b in filter_cells]
            assert filter_groups == [(282, 112), (113, 112), (74, 73)]
            write(STACK + 0x24C, STACK + 0x200)
            write(STACK + 0x254, 0)
            for i, (candidate, parent) in enumerate(filter_groups):
                for length, left, right in [(2, candidate, parent), (1, candidate, parent), (2, parent, candidate)]:
                    write(STACK + 0x200, right)
                    excluded = length == 2 and left == candidate
                    run(0x26F544, 0x26F624 if excluded else 0x26F5E0, sp=STACK, s4=left, s7=length)
                    assert get("a1") == (i if excluded else 3)

            # Enter the original startup-to-selector path with real cell IDs.
            exclusions = set()
            def note_exclusion(_uc, _pc, _size, _data):
                if get("a1") < 3:
                    exclusions.add((get("s4"), word(get("t2")), get("s7")))
            observer = cpu.hook_add(UC_HOOK_CODE, note_exclusion, begin=0x26F5D8, end=0x26F5D8)
            for cell, expected_edges in [(3577, {(282, 112, 2), (113, 112, 2)}), (2830, {(74, 73, 2)})]:
                exclusions.clear()
                write(0x3A4348, cell)
                write(0x3A434C, 0)
                write(0x3A4334, 0)
                run(0x271564, 0x26F1E0, sp=STACK, v0=0x3A0000, s5=0x3A0000)
                run(0x26F1E0, 0x26FA54)
                assert expected_edges <= exclusions
            cpu.hook_del(observer)

            # groups.dat has 17 records with four byte limits and four cell IDs.
            # For category 0 the edge test may require the seed group to be
            # represented by one of these IDs. Category 3 lists groups 183 and 1.
            capacity_table = word(0x3A44C8)
            assert capacity_table == map_base + 100496 and word(0x3A44CC) - capacity_table == 17*12
            assert struct.unpack("<4B4H", cpu.mem_read(capacity_table + 2*12, 12)) == (3, 4, 6, 6, 5301, 347, 0, 0)
            assert (cell_group(5301), cell_group(347)) == (183, 1)
            capacity_tests = [
                # seed cell, comparison PC, candidate, count, cap, next branch
                (360, 0x26F538, 94, 0, 3, 0x26F544),
                (360, 0x26F538, 93, 3, 3, 0x26F624),
                (343, 0x26F538, 94, 0, 0, 0x26F624),
                (3519, 0x26F538, 75, 4, 4, 0x26F624),
                (2408, 0x26F95C, 127, 2, 2, 0x26F974),
            ]
            for cell, compare, group, count, cap, destination in capacity_tests:
                write(0x3A4348, cell)
                write(0x3A434C, 0)
                write(0x3A4334, 0)
                run(0x271564, 0x26F1E0, sp=STACK, v0=0x3A0000, s5=0x3A0000)
                start = 0x26F1E0
                for attempt in range(128):
                    run(start, compare)
                    candidate = get("s4") if compare == 0x26F538 else word(get("sp") + get("t0"))
                    if (candidate, get("t2"), get("a2")) == (group, count, cap):
                        break
                    # Execute the comparison and stop before the conditional branch.
                    run(compare, compare + 4)
                    start = compare + 4
                else:
                    raise AssertionError((cell, group, count, cap))
                run(compare, compare + 4)
                assert get("v0") == int(count < cap)
                run(compare + 4, destination)
            for current_cell, next_group in ((360, 183), (361, 2), (362, 2)):
                cpu.mem_write(0x100000, saved_ram)
                cpu.context_restore(saved_cpu)
                high_lanes[:] = saved_lanes
                del sends[before:]
                request.clear()
                write(owner + 0x118, current_cell)
                write(owner + 0xC4, 0x3FC90FDA)
                write(0x3A9A14, 0x23)
                write(0x3AE33C, 1)
                write(0x3AAF68, 4)
                write(0x3AAF6C, 0)
                call(0x2970D8, a0=0)
                assert get("v0") == 0 and len(sends) == before
                assert word(0x3A4348) == current_cell and word(0x3A434C) & 0x7FFFFFFF == 0
                assert word(0x3A4330) == 1 and word(0x3AAF00) == 1
                call(0x2970D8, a0=0)
                assert {0x297490, 0x297494} <= visited
                assert word(0x3AAF68) == 4
                assert len(sends) == before + 1 and request["path"] == f"bigfiles\\{next_group}.big"
                assert request["user"] == SLOT + 0x1C and word(SLOT + 4) == 9
                assert word(ARRAY + 360 * 4) and word(ARRAY + 361 * 4)
                print(f"Current cell {current_cell} selects group {next_group} with group 1 resident")
                if current_cell == 361:
                    # Restart from group 1 alone and request the second slot
                    # through the live camera path, with a stale startup cell.
                    cpu.mem_write(0x100000, saved_ram)
                    cpu.context_restore(saved_cpu)
                    high_lanes[:] = saved_lanes
                    del sends[before:]
                    request.clear()
                    write(0x3A442C, 1)
                    write(0x3A4330, 2)
                    write(0x3AE33C, 1)
                    write(0x3A9A00, 2)
                    write(0x3A4348, 360)
                    seam = word(word(ARRAY + 361*4) + 4)
                    while seam and word(seam + 4) != 362:
                        seam = word(seam + 0xC)
                    assert seam
                    verts = [xyz(seam + 0x10 + j*16) for j in range(4)]
                    mid = tuple(sum(v)/4 for v in zip(*verts))
                    call(0x206350, a0=seam, a1=361, a2=plane, a3=n_addr)
                    normal2 = xyz(n_addr)
                    for j, side in enumerate((4, -4)):
                        point = tuple(c + side*n for c, n in zip(mid, normal2))
                        cpu.mem_write(points + j*16, struct.pack("<4f", *point, 1))
                    call(0x1C1FB8, a0=subject + 0x10, a1=points, a2=361)
                    write(subject + 0x2C0, 0)
                    cpu.mem_write(subject + 0xE0, bytes(cpu.mem_read(points + 16, 16)))
                    call(0x29A4C8, a0=0)
                    run(0x2710E0, 0x26F1E0, sp=STACK, ra=RETURN)
                    assert word(0x38CED4) == get("a1") == 361 and word(0x3A4348) == 360
                    camera_args = {r: get(r) for r in ("a0", "a1", "a2", "a3", "t0")}
                    camera_heading = cpu.reg_read(reg.UC_MIPS_REG_F12)
                    # Independently decode the first outgoing edges in groups.dat.
                    # The live sample starts in category zero. Coordinates in the
                    # outgoing point array are signed and measured in 32-unit steps.
                    edge_count, category, first_edge = struct.unpack_from("<BBH", metadata, 0x1C + 12*get("a0"))
                    assert category == 0
                    edge_table = 0x1C + 12*struct.unpack_from("<I", metadata, 12)[0]
                    cursor = edge_table + 2*first_edge
                    x, _, z = xyz(subject + 0x100)
                    grid_x, grid_z = int(x/32), int(z/32)
                    radians = struct.unpack("<f", struct.pack("<I", camera_heading))[0]
                    camera_angle = int(radians * (4096/math.tau)) % 4096

                    def weighted(score, angle, bearing):
                        gap = abs(angle - bearing)
                        gap = min(gap, 4096 - gap)
                        if gap <= 512:
                            return int(score / 2)
                        if gap <= 1024:
                            return int(score * 3 / 4)
                        return score

                    predicted = []
                    for _ in range(edge_count):
                        edge = struct.unpack_from("<H", metadata, cursor)[0]
                        cursor += 2
                        for _ in range(edge >> 12):
                            px, pz, direction = struct.unpack_from("<hhH", metadata, cursor)
                            cursor += 6
                            dx, dz = px - grid_x, pz - grid_z
                            bearing = int(math.atan2(dz, dx) * (4096/math.tau)) % 4096
                            score = weighted(-int(math.hypot(dx, dz)), direction, bearing)
                            predicted.append((edge & 0xFFF, bearing, weighted(score, camera_angle, bearing)))

                    observed = []
                    def observe_point(_cpu, _pc, _size, _user):
                        raw = get("s3") & 0xFFFFFFFF
                        score = raw if raw < 0x80000000 else raw - 0x100000000
                        observed.append((get("s4"), word(0x3A46D0), score))

                    watch = cpu.hook_add(UC_HOOK_CODE, observe_point, begin=0x26F7C0, end=0x26F7C0)
                    run(0x26F1E0, 0x26FA3C)
                    cpu.hook_del(watch)
                    assert len(predicted) == 12 and observed == predicted
                    assert get("s4") == max(predicted, key=lambda point: point[2])[0] == 2
                    run(0x26FA3C, 0x26FA54)
                    assert get("s7") == 8
                    ranked_groups = struct.unpack("<8I", cpu.mem_read(word(get("sp") + 0x24C), 32))
                    scores = struct.unpack("<8i", cpu.mem_read(get("sp") + 0x220, 32))
                    assert ranked_groups == (1, 2, 183, 6, 57, 3, 94, 93)
                    assert scores == (0x7FFFFFFF, -13, -185, -187, -219, -261, -370, -236)
                    run(0x26FA54, 0x2701B0)
                    assert len(sends) == before + 1 and request["path"] == "bigfiles\\2.big"
                    slot2 = request["user"]
                    desc, rpc_size = sends[-1]
                    buf = word(desc + 0x6C)
                    assert rpc_size == 0x70 and buf == BUFFER + 0x80000
                    reply2, sector2, size2, sum2 = (word(desc + n) for n in (0x60, 0x64, 0x68, 0x70))
                    with iso.open("rb") as disc:
                        disc.seek(PACK + sector2*2048)
                        group2 = disc.read(size2)
                    assert size2 == 521520 and sum2 == 0x7D974B76
                    assert word(ARRAY + 362*4) == 0
                    group1_entries = {cell: word(ARRAY + cell*4) for cell in expected}
                    # The character wrapper returns the accepted position in
                    # the supplied goal vector. Preserve one actor across actual
                    # publication to test whether a blocked goal survives.
                    mover, collision, move_goal = 0xCE4000, 0xCE4800, 0xCE5000
                    cpu.mem_write(mover, bytes(0x450))
                    cpu.mem_write(collision, bytes(0x100))
                    write(mover + 0x10, 1)
                    write(mover + 0x264, 1)
                    write(mover + 0x288, collision)
                    write(mover + 0x448, 0x3C6D08)
                    assert word(0x3C6D08 + 0xB4) == 0x170C98
                    write(collision + 0x24, 0x3C8DE8)
                    write(collision + 0x40, 0x200)
                    call(0x1C1FB8, a0=collision, a1=points, a2=361)
                    source_pos, target_pos = xyz(points), xyz(points + 16)

                    def dispatch_character_move():
                        # This frame's virtual call passes its stack vector as
                        # the goal, and uses the retail actor method table.
                        saved_sp = get("sp")
                        run(0x17B158, 0x17B170, s2=mover, sp=move_goal)
                        put(sp=saved_sp)

                    animation = 0xCE6000
                    write(mover + 0x2C, animation)
                    x, y, z = target_pos
                    pose_bytes = struct.pack("<4f", x, y-75, z, 1)
                    cpu.mem_write(animation + 0x6D0, pose_bytes)

                    def sample_character_pose(expected_cell):
                        # The parent re-reads the pose through the type-5
                        # dispatcher, then calls the same virtual move method.
                        regs, lanes = cpu.context_save(), high_lanes.copy()
                        run(0x17AFA0, 0x17B158, a0=mover, sp=move_goal + 0x1A0)
                        assert get("sp") == move_goal
                        assert bytes(cpu.mem_read(move_goal, 12)) == pose_bytes[:12]
                        run(0x17B158, 0x17B170)
                        cpu.context_restore(regs)
                        high_lanes[:] = lanes
                        assert bytes(cpu.mem_read(animation + 0x6D0, 16)) == pose_bytes
                        assert word(collision + 0x54) == int(expected_cell == 361)
                        assert word(collision + 0x20) == expected_cell
                        x, y, z = source_pos if expected_cell == 361 else target_pos
                        assert xyz(move_goal) == (x, y-75, z) and xyz(collision+0x10) == (x, y, z)

                    sample_character_pose(361)
                    def cross_group(expected_id):
                        call(0x1C1FB8, a0=probe, a1=points, a2=361)
                        initial = bytes(cpu.mem_read(probe, 0x30))
                        call(0x1C20B8, a0=probe, a1=probe, a2=points + 16)
                        assert word(probe + 0x20) == expected_id
                        if expected_id == 361:
                            assert bytes(cpu.mem_read(probe, 0x30)) == initial and get("v0") == 0
                        else:
                            assert get("v0") == 1
                        call(0x1C1FB8, a0=subject + 0x10, a1=points, a2=361)
                        write(subject + 0x2C0, 1)
                        write(subject + 0x464, 100)
                        write(subject + 0x468, 0)
                        write(subject + 0x46C, 0x3F800000)
                        write(0x35D708, 1)
                        write(0x3741FC, 0)
                        pose = xyz(points + 16)
                        cpu.mem_write(subject + 0x300, struct.pack("<3f", *pose))
                        cpu.mem_write(subject + 0x30C, struct.pack("<3f", pose[0] + 16, *pose[1:]))
                        call(0x29A4C8, a0=0)
                        call(0x213988, a0=subject)
                        assert xyz(target + 0xB0) == pose and word(0x38CED4) == expected_id
                    cross_group(361)
                    if pfs_iop:
                        worker.deliver(desc, reply2)
                    else:
                        cpu.mem_write(buf, group2)
                        write(reply2 + 0x40, 0)
                        write(reply2 + 0x44, 0)
                    call(0x2A1F60)
                    assert bytes(cpu.mem_read(buf, size2)) == group2
                    assert checksum_passes[-1] == (sum2, sum2) and word(slot2 + 4) == 5
                    cross_group(361)
                    run(0x2701E8, 0x27032C, s1=slot2, s6=1)
                    observed2 = (publications, allocated, models, instance_counts, first_cell_model_counts)
                    lengths2 = [len(seq) for seq in observed2]
                    pool2, copies2 = pool_backing, transform_copies
                    active_payload, active_buffer = group2, buf
                    for update in range(9):
                        run(0x2701E8, 0x270330, s1=slot2, s6=1)
                        cross_group(361 if update == 0 else 362)
                        if update == 0:
                            sample_character_pose(361)
                        elif update == 1:
                            assert word(ARRAY + 362*4) and word(collision + 0x54) == 1
                            dispatch_character_move()
                            assert word(collision + 0x20) == 361 and word(collision + 0x54) == 0
                            assert xyz(collision + 0x10) == source_pos
                            sample_character_pose(362)
                    assert word(slot2 + 4) == word(SLOT + 4) == 9
                    added = publications[lengths2[0]:]
                    assert len(added) == 17 and added[:4] == [364, 572, 363, 362]
                    assert all(word(ARRAY + cell*4) for cell in expected + added)
                    # Queue opposite directions through the native follow-actor producer
                    # while both cells exist. Each follower starts from its own primary.
                    followed, followed_tracker = 0xCCF000, 0xCCFC00
                    write(context + 0x10, followed)
                    write(followed + 0x288, followed_tracker)
                    followers = ((0xCCD000, 0xCCE000, 362, 361, source_pos),
                                 (0xCD0000, 0xCD1000, 361, 362, target_pos))
                    for follower, follower_tracker, source, dest, pos in followers:
                        ground = (pos[0], pos[1]-75, pos[2])
                        write(followed + 0xE8, dest)
                        cpu.mem_write(followed + 0x330, struct.pack("<4f", *ground, 1))
                        write(follower + 0x288, follower_tracker)
                        write(follower_tracker + 0x24, 0x3C8DE8)
                        call(0x1C1FB8, a0=follower_tracker, a1=points + (16 if source == 362 else 0), a2=source)
                        write(follower + 0xE8, source)
                        write(follower + 0xEC, source)
                        write(follower + 0x530, -1)
                        write(follower + 0x74, 1)
                        cpu.mem_write(follower + 0x330, struct.pack("<4f", ground[0]+60, *ground[1:], 1))
                        run(0x1B19D8, 0x1B1A54, a0=follower, sp=STACK, ra=RETURN)
                        run(0x1B1F30, 0x1B2154, t1=0x3B0000)
                        assert word(follower + 0x860) == 1
                        assert bytes(cpu.mem_read(follower + 0x540, 16)) == struct.pack("<4f", *ground, dest)
                    def seed_camera_from_actor(position):
                        mode = 0xCEEC00
                        write(context + 0x10, mover)
                        cpu.mem_write(animation + 0xA0, struct.pack("<4f", *position, 1))
                        run(0x143650, 0x143760, a0=mode, a1=subject, a2=1, sp=STACK, ra=RETURN)
                        put(sp=STACK)

                    seed_camera_from_actor(target_pos)
                    assert word(subject + 0x30) == word(subject + 0x110) == 362
                    assert word(subject + 0x150) == word(collision + 0x20) == 362
                    # Exercise the original eight-slot selector at its desired-list
                    # boundary. The scores and pressure slots are controlled inputs.
                    records = bytes(cpu.mem_read(SLOT, 8 * 0x1C))
                    def select_under_pressure(group, score, flag_a, flag_b, end):
                        write(STACK + 0x200, 1)
                        write(STACK + 0x204, group)
                        write(STACK + 0x224, score)
                        write(STACK + 0x24C, STACK + 0x200)
                        write(0x3A433C, flag_a)
                        write(0x3A4344, flag_b)
                        run(0x26FCC0, end, sp=STACK, s0=1, s7=2)

                    states = [9, 4, 9, 5, 9, 6, 9, 9]
                    scores = [4, -50, 20, 10, 10, -60, 40, 30]
                    for i, (group, state, score) in enumerate(zip([1, 11, 12, 13, 14, 15, 16, 17], states, scores)):
                        slot = SLOT + i * 0x1C
                        write(slot, group)
                        write(slot + 4, state)
                        write(slot + 8, score)
                    for flag_a, flag_b, boundary in [(0, 0, 19), (1, 0, 6), (0, 1, 6)]:
                        select_under_pressure(2, boundary, flag_a, flag_b, 0x26FFD0)
                        assert get("s3") == 4
                        select_under_pressure(2, boundary + 1, flag_a, flag_b, 0x2703E8)
                        assert get("a0") == SLOT + 3 * 0x1C and get("s3") == 10

                    # Keep the real groups in slots 0 and 1. Six busy slots
                    # force replacement before the next request can be issued.
                    cpu.mem_write(SLOT, records)
                    for i in range(2, 8):
                        slot = SLOT + i * 0x1C
                        write(slot, 10 + i)
                        write(slot + 4, 4)
                    write(SLOT + 8, 4)
                    write(slot2 + 8, 10)
                    select_under_pressure(183, 20, 0, 0, 0x2703E8)
                    assert get("a0") == slot2
                    run(0x2703E8, 0x26E050)
                    assert (get("a0"), get("a1")) == (183, 20) and word(slot2) == 0
                    assert all(word(ARRAY + cell*4) == 0 for cell in added)
                    assert all(word(ARRAY + cell*4) == obj for cell, obj in group1_entries.items())
                    count_before_reuse = len(sends)
                    run(0x26E050, 0x26FF48)
                    assert len(sends) == count_before_reuse + 1
                    assert request["user"] == slot2 and request["path"] == "bigfiles\\183.big"
                    assert word(sends[-1][0] + 0x6C) == buf
                    desc183 = sends[-1][0]
                    def publish_camera():
                        write(subject + 0x2C0, 0)
                        cpu.mem_write(subject + 0x120, bytes(cpu.mem_read(subject + 0x100, 16)))
                        run(0x1394D0, 0x13963C, s2=subject, s3=subject + 0xF0,
                            s5=subject + 0x100, s6=subject + 0x10, s7=0x3B0000, sp=STACK)
                        call(0x213988, a0=subject)

                    assert word(ARRAY + 362*4) == 0 and word(ARRAY + 361*4)
                    # Fork the existing 362 -> 361 queue with a separate actor, tracker and
                    # animation. Compare the two results of the segment-index check.
                    alt, alt_tracker, alt_anim = 0xD10000, 0xD11000, 0xD12000
                    original, original_tracker = followers[0][:2]
                    cpu.mem_write(alt, bytes(cpu.mem_read(original, 0x900)))
                    cpu.mem_write(alt_tracker, bytes(cpu.mem_read(original_tracker, 0x100)))
                    cpu.mem_write(alt_anim, bytes(cpu.mem_read(animation, 0x7000)))
                    write(alt + 0x288, alt_tracker)
                    write(alt + 0x2C, alt_anim)
                    write(alt + 0x864, 1)
                    write(context + 0x10, alt)
                    unchanged = bytes(cpu.mem_read(alt_tracker, 0x30))
                    for segment_index in (-1, 0):
                        run(0x1B19D8, 0x1B1A54, a0=alt, sp=STACK, ra=RETURN)
                        run(0x1B28FC, RETURN, fp=segment_index, s7=alt + 0x270)
                        assert word(alt + 0x860) == int(segment_index == -1)
                        assert word(alt + 0xE8) == (362 if segment_index == -1 else 361)
                        assert word(alt + 0xEC) == 362 and bytes(cpu.mem_read(alt_tracker, 0x30)) == unchanged
                    mirrors = bytes(cpu.mem_read(alt + 0xE8, 8))
                    write(STACK + 0xEC, alt + 0x350)
                    run(0x168474, 0x1684E4, fp=alt, sp=STACK)
                    assert word(alt + 0xE8) == word(alt + 0xEC) == word(alt_tracker + 0x20) == 362
                    # In the alternative fork explicitly invoke reset before mirror refresh.
                    cpu.mem_write(alt + 0xE8, mirrors)
                    cpu.mem_write(alt + 0x350, struct.pack("<4f", *source_pos, 1))
                    x, y, z = source_pos
                    cpu.mem_write(alt_anim + 0x6D0, struct.pack("<4f", x, y-75, z, 1))
                    call(0x1702D8, a0=alt, a1=0, sp=STACK)
                    assert word(alt + 0xE8) == word(alt + 0xEC) == word(alt_tracker + 0x20) == 361
                    write(context + 0x10, mover)
                    # On arrival both directions consume their original waypoint. The
                    # traversal fails only for the follower whose destination has retired.
                    for follower, follower_tracker, source, dest, pos in followers:
                        assert word(follower_tracker + 0x20) == word(follower + 0xE8) == source
                        write(follower + 0x54, 1)
                        write(follower + 0x864, 1)
                        cpu.mem_write(follower + 0x330, struct.pack("<4f", pos[0], pos[1]-75, pos[2], 1))
                        run(0x1B19D8, 0x1B1A54, a0=follower, sp=STACK, ra=RETURN)
                        run(0x1B25C4, 0x1B2698)
                        assert get("v0") == int(dest == 361)
                        run(0x1B2698, 0x1B26EC)
                        assert word(follower_tracker + 0x20) == word(follower + 0xE8) == dest
                        assert word(follower + 0xEC) == source
                        assert word(follower + 0x860) == word(follower + 0x864) == 0
                    # The two lateral steering probes share the stale primary mirror; the
                    # resident secondary remains available throughout both failures.
                    write(context + 0x10, followed)
                    write(follower + 0x2C, animation)
                    cpu.mem_write(follower + 0x340, bytes(cpu.mem_read(follower + 0x330, 16)))
                    for enabled in (0, 1):
                        write(follower + 0x514, enabled)
                        write(follower + 0x54, 1)
                        run(0x1B19D8, 0x1B1A54, a0=follower, sp=STACK, ra=RETURN)
                        run(0x1B1F30, 0x1B2730, t1=0x3B0000, s7=follower + 0x270)
                        assert word(follower + 0x54) == word(follower + 0x860) == 0
                        resume_at = 0x1B2730
                        if enabled:
                            for returned in (0x1B27F4, 0x1B285C):
                                run(resume_at, 0x1B2E40)
                                assert get("a2") == 362 and get("t0") & 0xFFFFFFFF == 0xFFFFFFFF
                                run(0x1B2E40, returned)
                                assert get("v0") == 0
                                resume_at = returned
                        run(resume_at, 0x1B2888)
                        assert word(follower + 0x870) == 0 and word(follower + 0xE8) == 362
                        assert word(follower_tracker + 0x20) == 362 and word(follower + 0xEC) == 361
                    write(context + 0x10, mover)
                    # The second follower's primary is now stale. A collision-checked
                    # enqueue to the first follower's resident position still fails.
                    call(0x1B2AD8, a0=follower, a1=followers[0][0] + 0x330, a2=361, sp=STACK)
                    assert get("v0") == 0 and word(follower + 0x860) == 0
                    publish_camera()
                    assert word(0x38CED4) == word(subject + 0x150) == 362
                    tracker_before = bytes(cpu.mem_read(collision, 0x30))
                    call(0x1C20B8, a0=collision, a1=collision, a2=points)
                    assert get("v0") == 0 and bytes(cpu.mem_read(collision, 0x30)) == tracker_before

                    # Invoke the reset explicitly with a missing secondary search seed and
                    # a resident primary seed supplied by the reference actor.
                    reference = 0xCEB000
                    write(context + 0x10, reference)
                    write(reference + 0xE8, 361)
                    write(reference + 0xEC, 362)
                    cpu.mem_write(reference + 0x350, struct.pack("<4f", *source_pos, 1))
                    write(mover + 0x264, 0)
                    write(mover + 0xE8, 362)
                    write(mover + 0xEC, 362)
                    x, y, z = source_pos
                    cpu.mem_write(animation + 0x6D0, struct.pack("<4f", x, y-75, z, 1))
                    # Constructor 0x18adc0 appends two components, +894, then the primary.
                    # Use a separate actor so the subsequent character reset sees its original state.
                    list_actor = 0xCE9000
                    nodes = [0xCEA000 + i*0x80 for i in range(4)]
                    members = [0xCEA400 + i*0x100 for i in range(4)]
                    for i, (node, member) in enumerate(zip(nodes, members)):
                        cpu.mem_write(member, bytes(0xE0))
                        write(member, 1)
                        write(member + 0x20, 362)
                        write(member + 0x24, (0x3C8CE8, 0x3C8CE8, 0x3C8D28, 0x3C8D68)[i])
                        write(member + 0x40, (0, 0, 0x400, 0x40200)[i])
                        write(member + 0x50, 1)
                        cpu.mem_write(member + 0x10, struct.pack("<4f", *target_pos, 1))
                        cpu.mem_write(member + 0x30, struct.pack("<4f", *source_pos, 1))
                        write(node, member)
                        write(node + 0x34, 0x3C8DE8)
                        write(node + 0x40, nodes[i+1] if i < 3 else 0)
                    write(list_actor + 0x288, members[-1])
                    write(list_actor + 0x894, members[2])
                    for offset, value in zip((0x8A4, 0x8A8, 0x8AC, 0x8B0), (members[-1], nodes[0], nodes[-1], 4)):
                        write(list_actor + offset, value)
                    run(0x198774, 0x19877C, s1=list_actor + 0x8A4, s3=list_actor, sp=STACK)
                    assert [word(member + 0x20) for member in members] == [0xFFFFFFFF]*3 + [362]

                    # The state-transition caller reaches reseed on both
                    # sides of the actor-kind test, even with a positive ID.
                    before_reset = bytes(cpu.mem_read(0x100000, 0xD00000))
                    reset_regs, reset_lanes = cpu.context_save(), high_lanes.copy()
                    for actor_kind in (1, -1):
                        write(mover + 0x10, actor_kind)
                        run(0x16A244, 0x1702D8, s4=mover, sp=STACK)
                        assert (get("a0"), get("a1"), get("ra")) == (mover, 0, 0x16A280)
                        assert word(collision + 0x20) == 362
                        if actor_kind == 1:
                            assert word(collision + 0x40) == 0x4026B
                        run(0x1702D8, 0x16A280)
                        assert word(collision + 0x20) == word(mover + 0xE8) == word(mover + 0xEC) == 361
                        cpu.mem_write(0x100000, before_reset)
                        cpu.context_restore(reset_regs)
                        high_lanes[:] = reset_lanes
                    del before_reset

                    # Dispatch the vehicle impact reaction using a controlled contact.
                    # Preserve the retirement fixture for the independent update guard.
                    before_impact = bytes(cpu.mem_read(0x100000, 0xD00000))
                    before_regs, before_lanes = cpu.context_save(), high_lanes.copy()
                    hit_object, hit_transform, hit_state = 0xDA0000, 0xDA1000, 0xDA2000
                    write(mover + 0x50, 0)
                    write(mover + 0x6C, 0)
                    write(mover + 0x74, 1)
                    write(mover + 0x1CC, 0)
                    write(collision + 0x20, 362)
                    write(hit_object + 0xF0, hit_transform)
                    write(hit_object + 0xF4, hit_state)
                    write(hit_state + 0xC24, 0xDA4000)
                    write(0x39BDC0 + 0xAC, -1)  # Empty sound catalogue.
                    write(collision + 0x58, 0)
                    run(0x168924, 0x16892C, fp=mover, sp=STACK)
                    assert word(mover + 0x50) == 0 and word(collision + 0x20) == 362
                    # Test the actor against the four XZ footprint edges, then pass the
                    # queued vehicle through the collision tracker's original sweep.
                    cpu.mem_write(hit_state + 0x930, struct.pack("<16f",
                        -10, 0, -10, 1, 10, 0, -10, 1, 10, 0, 10, 1, -10, 0, 10, 1))
                    contact_query = 0xDA5000
                    write(contact_query + 0x20, 362)
                    # A different vehicle producer considers the context actor before the
                    # general actor list. The same actor supplies the reset's fallback ID.
                    driver, driver_pose = 0xDB3000, 0xDB4000
                    write(context + 0x10, mover)
                    write(0x3699B4, 0)
                    write(mover + 0x10, -1)
                    write(mover + 0x1C, 1)
                    cpu.mem_write(mover + 0x350, struct.pack("<4f", *source_pos, 1))
                    write(driver + 0x3EC, driver_pose)
                    write(driver + 0x43C, hit_object)
                    cpu.mem_write(driver + 0x430, struct.pack("<2f", 20, 20))
                    cpu.mem_write(hit_state + 0x7E4, struct.pack("<f", 20))
                    primary_state = bytes(cpu.mem_read(0x100000, 0xD00000))
                    primary_regs, primary_lanes = cpu.context_save(), high_lanes.copy()
                    for x, y, fallback, end, refresh, attached in (
                            (0, 21, 362, 0x1C1360, False, False), (11, 0, 362, 0x1C1364, False, False),
                            (10, 20, 0, 0x1C1204, False, False), (10, 20, 362, 0x1C1204, False, False),
                            (10, 20, 361, 0x1C1204, False, False), (10, 20, 361, 0x1C1204, True, False),
                            (10, 20, 362, 0x1C1204, True, True)):
                        cpu.mem_write(0x100000, primary_state)
                        cpu.context_restore(primary_regs)
                        high_lanes[:] = primary_lanes
                        write(mover + 0xE8, fallback)
                        cpu.mem_write(mover + 0x330, struct.pack("<4f", x, y, 0, 1))
                        cpu.mem_write(STACK, bytes(16))
                        cpu.mem_write(STACK+0x40, bytes(16))
                        run(0x1BF608, end, sp=STACK, s0=driver, s2=STACK+0x40,
                            s1=0, s3=STACK+0x80, s4=STACK+0x90, v0=driver_pose)
                        if end != 0x1C1204:
                            assert word(collision + 0xC8) == 0
                            continue
                        assert word(collision + 0xC8) == hit_object
                        cpu.mem_write(hit_object + 0x70, struct.pack("<4f", 5, 0, 0, 0))
                        call(0x1C26E8, a0=collision, a1=collision, a2=contact_query)
                        assert word(collision + 0xA8) == 1 and word(collision + 0xC8) == 0
                        if attached:
                            # The contact was produced before attachment. Both mirror
                            # stores run, but the branch at 0x168514 skips impact dispatch.
                            write(hit_object + 0x20, 361)
                            write(mover + 0x1CC, hit_object)
                            run(0x168474, 0x1684E4, fp=mover, sp=STACK)
                            assert word(mover + 0xE8) == word(mover + 0xEC) == 361
                            run(0x1684E4, 0x1690F0)
                            assert word(mover + 0x50) == 0 and word(collision + 0x20) == 362
                            # Detach looks up the cell from a different, embedded vehicle
                            # tracker. Keep the outer ID at 361 in every trial.
                            # The controller-driven actor class uses a vehicle wrapper
                            # at +0x94. Isolate the subsequent default-class clip control.
                            def set_clip():
                                # One active animation channel, four frames, forward playback.
                                channel = animation + 0xB0
                                write(animation + 0x4C, 0)
                                write(channel + 0x28, 0)
                                write(channel + 0x2C, -1)
                                write(channel + 0x388, 0)
                                write(channel + 0x38, 0x3F800000)
                                write(channel + 0x78, 0x40800000)
                                write(channel + 0x98, 0xDB6000)
                                write(0xDB6000, 0xDB6100)
                                write(0xDB6100, 1)
                                return channel

                            input_state = bytes(cpu.mem_read(0x100000, 0xD00000))
                            input_regs, input_lanes = cpu.context_save(), high_lanes.copy()
                            write(mover + 0x448, 0x3C7FB8)
                            assert word(0x3C7FB8 + 0x94) == 0x18A388
                            cpu.mem_write(mover + 0x918, struct.pack("<f", 6))
                            for field in (0x968, 0x5FC, 0x46C, 0x9C, 0x6C, 0x3B8, 0x260, 0x3BC, 0x3D8):
                                write(mover + field, 0)
                            write(animation + 0xD8, -1)
                            cpu.mem_write(0x3741F8, struct.pack("<f", 1))
                            pad = word(0x3A5D60)
                            assert pad == 0x3DC238
                            call(0x278A28)
                            assert word(0x3DCA38) == 3 and word(0x3DCA3C) & 0xFFFF == 0xFFFF
                            # Raw hardware button bytes are active low. The game's decoder
                            # places their first byte in the high half of the held mask.
                            for raw, mask, suppress in ((b"\xff\xff", 0, 0), (b"\xdf\xff", 0x2000, 0),
                                                        (b"\xff\xef", 0x10, 0), (b"\xff\xdf", 0x20, 1),
                                                        (b"\xff\xdf", 0x20, 0)):
                                cpu.mem_write(0xDB9000, raw)
                                run(0x2A36A8, 0x2A37F0, a2=0x3DCA38, a3=0xDB9000, t0=pad)
                                assert word(pad + 8) & 0xFFFF == mask
                                write(0x3A3F60, suppress)
                                if suppress or mask != 0x20:
                                    run(0x193730, 0x193864, s0=mover, sp=STACK)
                                    assert word(mover + 0x50) == 0
                            write(hit_transform + 0x10, 0xDB6800)  # Empty model-node table.
                            write(hit_object + 0x20, 362)
                            write(hit_object + 0x30, 1)
                            write(hit_object + 0x50, 362)
                            write(hit_object + 0x54, 0x3C8DE8)
                            write(0x3AED5C, 0xDB0000)
                            write(0x3B7E90, hit_object)
                            cpu.mem_write(hit_object + 0x70, bytes(16))
                            run(0x193730, 0x18A388, s0=mover, sp=STACK)
                            assert get("ra") == 0x193848
                            run(0x18A388, 0x16EB10)
                            assert get("ra") == 0x18A508
                            run(0x16EB10, 0x16EF8C)
                            assert get("a1") == 15 and word(mover + 0x50) == 0
                            run(0x16EF8C, 0x16EF94)
                            assert get("v0") == 1 and word(mover + 0x50) == 15
                            # Supply a later clip sample while preserving the requested state.
                            channel = set_clip()
                            cpu.mem_write(channel + 0x48, struct.pack("<f", 3))
                            cpu.mem_write(mover + 0x36C, struct.pack("<f", 0.75))
                            assert word(0x3C7FB8 + 0xAC) == 0x18A690
                            for index in range(4):
                                write(0x3EE3F8 + 4 * index, 0xDB7000 + 32 * index)
                            for field, obj, member in ((0x7D0, 0xDB8500, 0x630), (0x7D4, 0xDB8000, 0x700)):
                                write(mover + field, obj)
                                call(0x1C5B68, a0=obj)
                                call(0x1C5BC8, a0=obj, a1=mover + member, a2=0, a3=0, t0=1)
                                write(obj + 0x3DC, 1)
                            write(0x3AED60, 0xDBB000)
                            write(mover + 0x894, 0xDBD000)
                            write(0xDBD024, 0x3C8DE8)
                            cpu.mem_write(hit_object + 0x40, struct.pack("<4f", *source_pos, 1))
                            write(mover + 0x8C, 2)
                            run(0x194FDC, 0x195820, s3=mover, sp=STACK)
                            assert word(mover + 0x1CC) == hit_object and word(mover + 0x50) == 15
                            write(mover + 0x8C, 0)
                            clip_state = bytes(cpu.mem_read(0x100000, 0xD00000))
                            clip_regs, clip_lanes = cpu.context_save(), high_lanes.copy()
                            for embedded, expected_cell in ((362, 0), (361, 361)):
                                cpu.mem_write(0x100000, clip_state)
                                cpu.context_restore(clip_regs)
                                high_lanes[:] = clip_lanes
                                write(hit_object + 0x50, embedded)
                                run(0x194FDC, 0x18A690, s3=mover, sp=STACK)
                                assert get("ra") == 0x195254 and get("a0") == mover
                                run(0x18A690, 0x170780)
                                assert get("ra") == 0x18A8F4
                                run(0x170780, 0x18A8F4)
                                assert word(mover + 0x1CC) == 0 and word(hit_object + 0x20) == 362
                                assert word(mover + 0xE8) == word(mover + 0xEC) == word(collision + 0x20) == expected_cell
                            del clip_state
                            cpu.mem_write(0x100000, input_state)
                            del input_state
                            cpu.context_restore(input_regs)
                            high_lanes[:] = input_lanes
                            channel = set_clip()
                            write(mover + 0x448, 0x3C7250)
                            assert word(0x3C7250 + 0xAC) == 0x17A688
                            write(0x3AED5C, 0xDB0000)
                            cpu.mem_write(0xDB008B, bytes([1]))
                            for mode, frame, prior, linked, stop_pc in (
                                    (15, 2, 0.5, True, 0x17B648), (15, 3, 0.9, True, 0x17B644),
                                    (15, 3, 0.75, False, 0x17B644), (16, 3, 0.75, True, 0x17B644)):
                                write(mover + 0x1CC, hit_object if linked else 0)
                                write(mover + 0x50, mode)
                                cpu.mem_write(channel + 0x48, struct.pack("<f", frame))
                                cpu.mem_write(mover + 0x36C, struct.pack("<f", prior))
                                run(0x17B530, stop_pc, s2=mover, sp=STACK)
                                assert word(mover + 0x1CC) == (hit_object if linked else 0)
                            write(mover + 0x50, 15)
                            event_record = 0xDA8040
                            assert string(0x356C40) == b"OutCar"
                            cpu.mem_write(event_record, string(0x356C40).ljust(36, b"\0"))
                            call(0x11F048, a0=event_record, sp=STACK)
                            assert get("v0") == 0x14
                            for embedded in (361, 362, 0, 0xFFFFFFFF):
                                write(mover + 0x1CC, hit_object)
                                write(mover + 0xE8, 361)
                                write(mover + 0xEC, 361)
                                write(collision + 0x20, 362)
                                cpu.mem_write(0xDA8000, struct.pack("<4f", *source_pos, 1))
                                write(hit_object + 0x54, 0x3C8DE8)
                                call(0x1C1FB8, a0=hit_object + 0x30, a1=0xDA8000, a2=embedded)
                                cell = 361 if embedded == 361 else 0
                                # The named event resets IDs but retains the attachment.
                                prior_flag = word(mover + 0x264)
                                write(mover + 0x264, 1)
                                call(0x16CAA0, a0=mover, a1=event_record, sp=STACK)
                                assert word(mover + 0x264) == 0 and word(mover + 0x1CC) == hit_object
                                assert word(mover + 0xE8) == word(mover + 0xEC) == word(collision + 0x20) == cell
                                write(mover + 0x264, prior_flag)
                                write(mover + 0xE8, 361)
                                write(mover + 0xEC, 361)
                                write(collision + 0x20, 362)
                                run(0x17B530, 0x17A740, s2=mover, sp=STACK)
                                assert word(mover + 0x1CC) == 0 and word(hit_object + 0x20) == 361
                                assert word(hit_object + 0x50) == embedded
                                assert word(mover + 0xE8) == word(mover + 0xEC) == word(collision + 0x20) == cell
                                if cell == 0:
                                    # The ordinary frame uses a literal -1 guard.
                                    run(0x17AFB0, 0x17AFB4)
                                    write(mover + 0x74, 0)
                                    write(mover + 0x130, 1)
                                    run(0x17B170, 0x17B1A4, s2=mover, sp=STACK)
                                    assert word(mover + 0xE8) == word(mover + 0xEC) == word(collision + 0x20) == 0
                            continue
                        if refresh:
                            # The on-foot actor update first copies the primary ID into
                            # +0xe8 and attempts a separate move for the secondary ID.
                            write(STACK + 0xEC, mover + 0x350)
                            run(0x168474, 0x1684AC, fp=mover, sp=STACK)
                            assert word(mover + 0xE8) == 362
                            run(0x1684AC, 0x16A278)
                            assert word(mover + 0xEC) == 362
                        else:
                            run(0x168924, 0x16A278, fp=mover, sp=STACK)
                        assert word(mover + 0x50) == 0x12 and word(collision + 0x20) == 362
                        run(0x16A278, 0x16A280)
                        assert word(collision + 0x20) == word(mover + 0xE8) == word(mover + 0xEC) == (362 if refresh else fallback)
                    cpu.mem_write(0x100000, primary_state)
                    del primary_state
                    cpu.context_restore(primary_regs)
                    high_lanes[:] = primary_lanes
                    write(context + 0x10, reference)
                    # One actor in the live list, one enabled vehicle in slot zero.
                    write(0x3699B4, mover)
                    write(mover + 0x450, 0)
                    write(0x3B7E90, hit_object)
                    write(hit_object + 0x20, 361)
                    write(0x3AED5C, 0xDB0000)
                    write(0xDB0000 + 0x20, 1)
                    write(0xDA4000 + 0xC0, 0x41200000)
                    for kind, stage, count in ((-1, 3, 0), (-3, 2, 0), (-3, 3, 1), (-2, 0, 1)):
                        write(mover + 0x10, kind)
                        write(mover + 0x568, stage)
                        run(0x2ADDF0, 0x2D3AAC, sp=STACK)
                        assert word(get("fp") + 0xE8) == count
                    for x, speed, inside, fast in ((11, 5, False, False),
                                                  (10, 4.999, True, False), (0, 4.999, True, False),
                                                  (0, 5, True, True)):
                        write(collision + 0xC8, 0)
                        cpu.mem_write(mover + 0x330, struct.pack("<4f", x, 0, 0, 1))
                        run(0x2ADDF0, 0x2D3D04 if inside else 0x2D3E74, sp=STACK)
                        assert word(collision + 0xC8) == (hit_object if inside else 0)
                        cpu.mem_write(hit_object + 0x70, struct.pack("<4f", speed, 0, 0, 0))
                        call(0x1C26E8, a0=collision, a1=collision, a2=contact_query)
                        assert word(collision + 0x58) == (0x200 if inside else 0)
                        assert word(collision + 0xA8) == int(fast) and word(collision + 0xC8) == 0
                        if inside:
                            assert word(collision + 0x50) == 1 and word(collision + 0xA4) == hit_object
                        if not fast:
                            run(0x168924, 0x16892C, fp=mover, sp=STACK)
                            assert word(mover + 0x50) == 0 and word(collision + 0x20) == 362

                    run(0x168924, 0x1692E4, fp=mover, sp=STACK)
                    assert word(mover + 0x50) == 0x12 and word(collision + 0x20) == 362
                    run(0x1692E4, 0x16A278)
                    assert word(collision + 0x20) == 362
                    run(0x16A278, 0x16A280)
                    assert word(collision + 0x20) == word(mover + 0xE8) == word(mover + 0xEC) == 361
                    cpu.mem_write(0x100000, before_impact)
                    cpu.context_restore(before_regs)
                    high_lanes[:] = before_lanes
                    # Re-run the original update guard on the same retired cell.
                    # The prologue sets fp=-1 at 0x17afb0.
                    run(0x17AFB0, 0x17AFB4)
                    write(mover + 0x74, 0)
                    write(mover + 0x130, 1)
                    for tracker_id in (0, 362, -1):
                        write(collision + 0x20, tracker_id)
                        run(0x17B170, 0x17B1A4, s2=mover, sp=STACK)
                        assert word(collision + 0x20) == (361 if tracker_id == -1 else tracker_id)
                        assert word(mover + 0xE8) == (361 if tracker_id == -1 else 362)
                    assert word(mover + 0xE8) == word(mover + 0xEC) == word(collision + 0x20) == 361
                    assert xyz(collision + 0x10) == source_pos
                    seed_camera_from_actor(source_pos)
                    assert word(subject + 0x30) == word(subject + 0x110) == 361
                    publish_camera()
                    assert word(subject + 0x150) == word(0x38CED4) == 361
                    print("Camera published retired cell 362 until explicit actor reseed and mode re-entry selected 361")
                    reply183, sector183, size183, _, sum183 = (word(desc183 + n) for n in (0x60, 0x64, 0x68, 0x6C, 0x70))
                    assert (sector183, size183, sum183) == (106818, 521072, 0xCBFBA9A6)
                    cells183 = [5302, 5299, 5298, 5300, 5222, 573, 5220, 340, 5216, 341, 5301, 5539, 348, 349]
                    # Two actual portals from resident group 1 lead to cells
                    # published in different updates of the replacement group.
                    def portal_segment(source, dest):
                        edge = word(word(ARRAY + source*4) + 4)
                        while edge and word(edge + 4) != dest:
                            edge = word(edge + 0xC)
                        assert edge
                        vertices = [xyz(edge + 0x10 + j*16) for j in range(4)]
                        mid = tuple(sum(axis)/4 for axis in zip(*vertices))
                        call(0x206350, a0=edge, a1=source, a2=plane, a3=n_addr)
                        normal = xyz(n_addr)
                        positions = [tuple(c + side*n for c, n in zip(mid, normal)) for side in (4, -4)]
                        return source, dest, positions

                    def check_portals(probes, published_cells):
                        saved_points = bytes(cpu.mem_read(points, 32))
                        for source, dest, positions in probes:
                            for j, pos in enumerate(positions):
                                cpu.mem_write(points + j*16, struct.pack("<4f", *pos, 1))
                            call(0x1C1FB8, a0=probe, a1=points, a2=source)
                            call(0x1C20B8, a0=probe, a1=probe, a2=points + 16)
                            opened = dest in published_cells
                            assert get("v0") == int(opened) and word(probe + 0x20) == (dest if opened else source)
                        cpu.mem_write(points, saved_points)

                    probes183 = [portal_segment(344, 5301), portal_segment(7657, 349)]
                    def assert_replacement_cells(published_count):
                        assert all(word(ARRAY + cell*4) == obj for cell, obj in group1_entries.items())
                        assert all(word(ARRAY + cell*4) == 0 for cell in added)
                        for i, cell in enumerate(cells183):
                            call(0x206688, a0=cell)
                            obj = get("v0")
                            assert obj == word(ARRAY + cell*4)
                            assert (obj != 0) == (i < published_count)
                            if obj:
                                assert word(obj) == cell
                        check_portals(probes183, cells183[:published_count])

                    assert_replacement_cells(0)
                    with iso.open("rb") as disc:
                        disc.seek(PACK + sector183*2048)
                        group183 = disc.read(size183)
                    if pfs_iop:
                        worker.deliver(desc183, reply183)
                    else:
                        cpu.mem_write(buf, group183)
                        write(reply183 + 0x40, 0)
                        write(reply183 + 0x44, 0)
                    call(0x2A1F60)
                    assert bytes(cpu.mem_read(buf, size183)) == group183
                    assert checksum_passes[-1] == (sum183, sum183) and word(slot2 + 4) == 5
                    assert_replacement_cells(0)
                    active_payload = group183
                    run(0x2701E8, 0x27032C, s1=slot2, s6=1)
                    assert_replacement_cells(0)
                    start183 = len(publications)
                    for n in range(2, len(cells183) + 1, 2):
                        run(0x2701E8, 0x270330, s1=slot2, s6=1)
                        assert publications[start183:] == cells183[:n]
                        assert_replacement_cells(n)
                    assert word(slot2 + 4) == 9
                    print("Group 183 reused slot 1; portals 344 -> 5301 and 7657 -> 349 opened on parser updates 6 and 7")
                    cross_group(361)
                    print("361 -> 362 opened on the second group-2 update and closed after group-2 retirement")
                    # Age a real resident group while the desired group is
                    # refreshed from INT_MIN. Record each guest write to catch
                    # any transient store in the branch-likely delay slot.
                    expired = 0x80000000
                    score_writes = []
                    def record_score(_cpu, _access, address, size, value, _data):
                        assert address == slot2 + 8 and size == 4
                        score_writes.append(value & 0xFFFFFFFF)

                    def age_slots(mode):
                        write(STACK + 0x200, 1)
                        write(STACK + 0x220, 42)
                        write(STACK + 0x24C, STACK + 0x200)
                        write(0x3A4330, mode)
                        run(0x26FA54, 0x26FB7C, sp=STACK, s7=1)

                    watch = cpu.hook_add(UC_HOOK_MEM_WRITE, record_score, begin=slot2 + 8, end=slot2 + 8)
                    for initial, first_score in [(-1199, -1209), (-1200, expired)]:
                        write(slot2 + 8, initial)
                        write(SLOT + 8, expired)
                        score_writes.clear()
                        age_slots(3)
                        assert score_writes == [first_score & 0xFFFFFFFF] and word(SLOT + 8) == 42
                        age_slots(3)
                        assert score_writes == [first_score & 0xFFFFFFFF, expired]
                        assert word(slot2 + 4) == 9
                        assert_replacement_cells(14)
                    cpu.hook_del(watch)
                    write(0x3A4350, 1)
                    age_slots(1)
                    assert word(slot2) == word(slot2 + 4) == 0
                    assert_replacement_cells(0)
                    print("Omitted group 183 aged to INT_MIN, stayed resident in mode 3, and retired in mode 1")
                    for seq, original_len in zip(observed2, lengths2):
                        del seq[original_len:]
                    pool_backing, transform_copies = pool2, copies2
                    active_payload, active_buffer = transfer, BUFFER
                    # Fresh eight-slot transfer arena keeps retail 512 KiB
                    # strides clear of the harness's camera and object storage.
                    cpu.mem_write(0x100000, saved_ram)
                    cpu.context_restore(saved_cpu)
                    high_lanes[:] = saved_lanes
                    call(0x2703E8, a0=SLOT)
                    assert get("v0") == 1 and all(word(SLOT + i*0x1C) == 0 for i in range(8))
                    arena = 0x1000000
                    cpu.mem_map(arena, 0x800000)
                    pool_backing = arena + 0x400000
                    pool_limit = arena + 0x800000
                    write(0x3A44B4, arena)
                    write(0x3A4330, 3)
                    live_entries = {}
                    camera_groups = [1, 2, 183, 6, 57, 3, 94, 93]
                    published_by_group = {}

                    def stage_requested_group(i, desired):
                        nonlocal active_payload, active_buffer
                        group_slot = SLOT + i*0x1C
                        assert request["user"] == group_slot
                        desc3, rpc_size = sends[-1]
                        reply3, sector3, size3, buf3, sum3 = (word(desc3+n) for n in (0x60,0x64,0x68,0x6C,0x70))
                        assert (size3, sector3, sum3) == struct.unpack_from(
                            "<III", header, group_directory + (desired - first) * 12)
                        assert rpc_size == 0x70 and buf3 == arena + i*0x80000
                        with iso.open("rb") as disc:
                            disc.seek(PACK + sector3*2048)
                            active_payload = disc.read(size3)
                        active_buffer = buf3
                        if pfs_iop:
                            worker.deliver(desc3, reply3)
                        else:
                            cpu.mem_write(buf3, active_payload)
                            write(reply3 + 0x40, 0)
                            write(reply3 + 0x44, 0)
                        return group_slot, size3, sum3

                    def receive_requested_group(i, desired):
                        group_slot, size3, sum3 = stage_requested_group(i, desired)
                        call(0x2A1F60)
                        assert checksum_passes[-1] == (sum3, sum3) and word(group_slot + 4) == 5
                        assert bytes(cpu.mem_read(active_buffer, size3)) == active_payload
                        return group_slot, size3

                    def publish_requested_group(i, desired):
                        group_slot, size3 = receive_requested_group(i, desired)
                        order, pos = [], 0
                        while pos < size3:
                            tag, length, cell = struct.unpack_from("<8sII", active_payload, pos)
                            if tag == b"fileEnd\0":
                                order.append(cell)
                            pos += length + 16
                        assert pos == size3 and order and live_entries.keys().isdisjoint(order)
                        assert all(word(ARRAY + cell*4) == 0 for cell in order)
                        seams = {95: [(3222, 3224), (3227, 3224)], 8: [(402, 7676), (347, 352)]}
                        probes = [portal_segment(source, dest) for source, dest in seams.get(desired, [])]
                        check_portals(probes, [])
                        start = len(publications)
                        call(0x2701B0)
                        assert word(group_slot + 4) == 6
                        for published in range(0, len(order), 2):
                            call(0x2701B0)
                            assert publications[start:] == order[:published + 2]
                            check_portals(probes, order[:published + 2])
                            assert all(word(ARRAY + cell*4) == obj for cell, obj in live_entries.items())
                        assert publications[start:] == order and word(group_slot + 4) == 9
                        assert all(word(ARRAY + cell*4) == obj for cell, obj in live_entries.items())
                        assert all(word(word(ARRAY + cell*4)) == cell for cell in order)
                        live_entries.update({cell: word(ARRAY + cell*4) for cell in order})
                        assert word(group_slot) == desired
                        published_by_group[desired] = order

                    def remove_retired_entries(group):
                        for cell in published_by_group.pop(group):
                            assert word(ARRAY + cell*4) == 0
                            del live_entries[cell]
                        assert all(word(ARRAY + cell*4) == obj for cell, obj in live_entries.items())

                    for i, desired in enumerate(camera_groups):
                        prior = len(sends)
                        cpu.reg_write(reg.UC_MIPS_REG_F12, camera_heading)
                        put(sp=STACK)
                        call(0x26F1E0, **camera_args)
                        assert len(sends) == prior + 1 and request["path"] == f"bigfiles\\{desired}.big", (i, request)
                        publish_requested_group(i, desired)
                    prior = len(sends)
                    cpu.reg_write(reg.UC_MIPS_REG_F12, camera_heading)
                    call(0x26F1E0, **camera_args)
                    assert len(sends) == prior and len(live_entries) == 134
                    assert all(word(ARRAY + cell*4) == obj for cell, obj in live_entries.items())
                    assert all(word(SLOT + i*0x1C) == group and word(SLOT + i*0x1C + 4) == 9
                               for i, group in enumerate(camera_groups))
                    print("Fixed camera filled all eight slots with 134 resident cells; ninth pass issued no request")
                    # The cutoff first considers a missing group in the camera's
                    # category. After retirement the request scans list order.
                    # A separate actor is in an omitted group; the selector samples camera cell 360.
                    actor_cell = published_by_group[3][0]
                    assert reverse_args["a0"] == 1 and reverse_args["a1"] == 360
                    assert word(actor + 0x288) == tracker and word(ARRAY + actor_cell*4)
                    write(actor + 0xE8, actor_cell)
                    write(tracker + 0x20, actor_cell)
                    write(SLOT + 8, 0x80000000)
                    fixed_entries = dict(live_entries)
                    victim = SLOT + 5*0x1C
                    for minimum in (-271, -281, -291):
                        cpu.reg_write(reg.UC_MIPS_REG_F12, reverse_heading)
                        run(0x26F1E0, 0x26FD74, ra=RETURN, **reverse_args)
                        desired_list = word(get("sp") + 0x24C)
                        desired = [word(desired_list + i*4) for i in range(get("s7"))]
                        assert desired == [1, 2, 183, 57, 94, 93, 95, 8]
                        assert desired[get("s0")] == 8
                        scores = get("sp") + 0x220
                        assert int.from_bytes(cpu.mem_read(scores + get("s0")*4, 4), "little", signed=True) == -280
                        categories = word(0x3A44C0)
                        assert cpu.mem_read(categories + 95*12 + 1, 1)[0] == 3
                        assert cpu.mem_read(categories + 8*12 + 1, 1)[0] == word(0x3A433C) == 0
                        assert word(0x3A4344) == 1
                        assert (get("s3") & 0xFFFFFFFF) == word(victim + 8) == (minimum & 0xFFFFFFFF)
                        if minimum != -291:
                            run(0x26FD74, 0x26FFD0)
                            run(0x26FFD0, RETURN)
                            assert len(sends) == prior and word(victim) == 3 and word(victim + 4) == 9
                            assert all(word(ARRAY + cell*4) == obj for cell, obj in live_entries.items())
                    run(0x26FD74, 0x2703E8)
                    assert get("a0") == victim and word(victim) == 3
                    run(0x2703E8, 0x26E050)
                    assert get("a0") == 95 and word(victim) == 0 and word(victim + 4) == 0
                    run(0x26E050, RETURN)
                    assert len(sends) == prior + 1 and request["path"] == "bigfiles\\95.big"
                    assert request["user"] == victim and word(victim + 4) == 4
                    assert word(sends[-1][0] + 0x6C) == arena + 5*0x80000
                    print("Changed camera tested group 8 three times, then retired group 3 and requested group 95")
                    assert word(SLOT + 8) == 0x7FFFFFFF and word(ARRAY + 360*4)
                    assert word(actor + 0xE8) == word(tracker + 0x20) == actor_cell
                    assert word(ARRAY + actor_cell*4) == 0
                    print(f"Camera group 1 retained cell 360 while actor cell {actor_cell} lost its lookup")
                    remove_retired_entries(3)
                    publish_requested_group(5, 95)
                    assert published_by_group[95] == [3255, 3226, 3224] and len(live_entries) == 110
                    remaining_victim = SLOT + 3*0x1C
                    before_second = len(sends)
                    for minimum in (-227, -237, -247, -257, -267, -277, -287):
                        cpu.reg_write(reg.UC_MIPS_REG_F12, reverse_heading)
                        run(0x26F1E0, 0x26FD74, ra=RETURN, **reverse_args)
                        assert word(remaining_victim) == 6 and word(remaining_victim + 8) == (minimum & 0xFFFFFFFF)
                        assert (get("s3") & 0xFFFFFFFF) == (minimum & 0xFFFFFFFF)
                        if minimum != -287:
                            run(0x26FD74, 0x26FFD0)
                            run(0x26FFD0, RETURN)
                            assert len(sends) == before_second and word(remaining_victim + 4) == 9
                    run(0x26FD74, 0x2703E8)
                    assert get("a0") == remaining_victim
                    run(0x2703E8, 0x26E050)
                    assert get("a0") == 8 and word(remaining_victim + 4) == 0
                    run(0x26E050, RETURN)
                    assert len(sends) == before_second + 1 and request["path"] == "bigfiles\\8.big"
                    remove_retired_entries(6)
                    publish_requested_group(3, 8)
                    assert len(published_by_group[8]) == 16 and len(live_entries) == 102
                    cpu.reg_write(reg.UC_MIPS_REG_F12, reverse_heading)
                    call(0x26F1E0, **reverse_args)
                    assert len(sends) == before_second + 1
                    assert [word(SLOT + i*0x1C) for i in range(8)] == [1, 2, 183, 8, 57, 95, 94, 93]
                    assert all(word(SLOT + i*0x1C + 4) == 9 for i in range(8))
                    assert all(word(ARRAY + cell*4) == obj for cell, obj in live_entries.items())
                    print("Seven more selector passes replaced group 6 with 8; changed camera settled at 102 cells")
                    first_position = {g: set(published_by_group[g]) for g in published_by_group}
                    for old_group, new_group, slot_index, total in ((8, 6, 3, 110), (95, 3, 5, 134)):
                        old_count = len(sends)
                        cpu.reg_write(reg.UC_MIPS_REG_F12, camera_heading)
                        call(0x26F1E0, **camera_args)
                        assert len(sends) == old_count + 1
                        assert request["path"] == f"bigfiles\\{new_group}.big"
                        remove_retired_entries(old_group)
                        publish_requested_group(slot_index, new_group)
                        assert len(live_entries) == total
                        assert all(word(ARRAY + cell*4) == 0 for cell in first_position[old_group])
                    assert live_entries.keys() == fixed_entries.keys()
                    reloaded = set(published_by_group[3] + published_by_group[6])
                    assert len(reloaded) == 51
                    for cell, obj in live_entries.items():
                        assert (obj != fixed_entries[cell]) == (cell in reloaded)
                    prior = len(sends)
                    cpu.reg_write(reg.UC_MIPS_REG_F12, camera_heading)
                    call(0x26F1E0, **camera_args)
                    assert len(sends) == prior
                    print("Returning camera reloaded 51 cells over two passes and preserved 83 original pointers")
                    # The candidate workspace holds 64 (group, score) pairs.
                    # A full table can still improve an existing group's score.
                    candidate_base = STACK
                    candidate_data = b"".join(struct.pack("<Ii", i + 1, -90) for i in range(64))
                    for count, group, score, expected_count, expected_index in (
                        (63, 64, -20, 64, 63), (64, 65, -1, 64, None),
                        (64, 64, -90, 64, None), (64, 64, -91, 64, None),
                        (64, 64, -89, 64, 63), (64, 1, -89, 64, 0),
                    ):
                        cpu.mem_write(candidate_base, candidate_data + bytes(8))
                        writes = []
                        def watch_candidate(_cpu, _access, addr, size, value, _data):
                            writes.append((addr - candidate_base, size, value & 0xFFFFFFFF))

                        watch = cpu.hook_add(UC_HOOK_MEM_WRITE, watch_candidate,
                                             begin=candidate_base, end=candidate_base + len(candidate_data) + 7)
                        run(0x26F7BC, 0x26F840, sp=candidate_base, s2=1, s3=score, s4=group,
                            s5=candidate_base + count*8, s6=count, t2=candidate_base + 4)
                        cpu.hook_del(watch)
                        assert get("s6") == expected_count
                        modified = bytearray(candidate_data + bytes(8))
                        expected_writes = []
                        if expected_index is not None:
                            pos = expected_index*8
                            struct.pack_into("<Ii", modified, pos, group, score)
                            expected_writes.append((pos + 4, 4, score & 0xFFFFFFFF))
                            if count < expected_count:
                                expected_writes.append((pos, 4, group))
                        assert writes == expected_writes
                        assert bytes(cpu.mem_read(candidate_base, len(modified))) == modified
                    for heading, bearing, gap in (
                        (4095, 1, 2), (0, 2048, 2048), (0, 2049, 2047), (1024, 1024, 0),
                    ):
                        write(0x3A46D0, bearing)
                        run(0x26E21C, 0x26E248, s0=heading, s1=0x3A0000, sp=STACK)
                        assert get("v0") == gap

                    # Exercise the two angular weights on the same odd negative
                    # score. The guest reloads camera heading from this frame.
                    write(0x3A46D0, 1)
                    for angle, heading, intermediate, final in (
                        (512, 513, -7, -3), (513, 1025, -11, -8),
                        (1025, 4095, -15, -7), (1024, 1026, -11, -11),
                    ):
                        cpu.mem_write(STACK + 0x290, struct.pack("<QQ", heading, 0))
                        run(0x26F6DC, 0x26F728, sp=STACK, v0=angle, s3=-15, fp=-1)
                        assert get("s3") & 0xFFFFFFFF == intermediate & 0xFFFFFFFF
                        run(0x26F728, 0x26F78C)
                        assert get("s3") & 0xFFFFFFFF == final & 0xFFFFFFFF
                    # Start at the frame loop's indirect callback and return to its caller.
                    def dispatch_frame():
                        run(0x29A188, 0x29A1A0, sp=STACK, s6=0x3B0000, s5=0x3A0000, s2=0)

                    def default_camera_tick(expected_reads, expected_active, expected_id):
                        reads = []
                        copied = []
                        def observe_tail(_uc, pc, _size, _data):
                            if pc in (0x139504, 0x13953C):
                                reads.append((get("a0"), get("v0")))
                            elif pc == 0x1395FC:
                                copied.append(word(subject + 0x150))
                        watch = cpu.hook_add(UC_HOOK_CODE, observe_tail, begin=0x139504, end=0x1395FC)
                        try:
                            run(0x139140, 0x13A940, a0=subject, sp=STACK, ra=RETURN)
                            assert get("a0") == default_mode and get("a1") == subject
                            run(0x13A940, RETURN)
                        finally:
                            cpu.hook_del(watch)
                        assert reads == [(cell, word(ARRAY + cell*4)) for cell in expected_reads]
                        assert copied == ([expected_id] if len(expected_reads) == 2 else [])
                        assert word(subject + 0x130) == expected_active
                        call(0x213988, a0=subject)
                        assert word(subject + 0x150) == word(0x38CED4) == expected_id

                    # Render the resident base cell before the campaign unloads its group.
                    assert word(subject) == 1 and word(subject + 0x1B0) == default_mode
                    assert word(subject + 0x2C0) == 0 and word(ARRAY + 361*4)
                    cpu.mem_write(points, struct.pack("<4f", *source_pos, 1))
                    cpu.mem_write(subject + 0xE0, bytes(cpu.mem_read(points, 16)))
                    call(0x1C1FB8, a0=subject + 0x10, a1=points, a2=361)
                    default_camera_tick([361, 361], 1, 361)
                    overlay = 0xC83500
                    write(0x392520, overlay)
                    write(0x392704, 0)
                    write(0x3AAE4C, 0)
                    write(0x3AB25C, 0x296F30)
                    call(0x243CC8, a0=overlay)
                    cpu.mem_write(0x3741F8, struct.pack("<2f", 60, 1/60))
                    for expected_alpha in range(9, 127, 9):
                        call(0x243F80, a0=overlay)
                        assert word(overlay + 0xC) == expected_alpha
                    dispatch_frame()
                    assert word(0x3AB25C) == 0x296F30
                    call(0x243F80, a0=overlay)
                    assert word(overlay + 0xC) == 128 and word(overlay + 0x34) == 0
                    # The independent actor also points into the group being reserved.
                    write(tracker + 0x20, 361)
                    write(actor + 0xE8, 361)
                    assert word(ARRAY + 361*4) == live_entries[361]
                    # Real campaign slots select distinct callbacks and cutscene reservation counts.
                    write(0x3A4330, 0)
                    for row, slot, callback, table_id, counts in (
                        (9, 1, 0x2970D8, None, None), (28, 0, 0x2979F0, None, None),
                        (13, 0, 0x298018, 11, (0, 0)), (9, 2, 0x298018, 8, (1, 4)),
                    ):
                        write(0x3A9A0C, row)
                        write(0x3A9A10, slot)
                        write(0x3AB25C, 0x296F30)
                        dispatch_frame()
                        assert word(0x3AB25C) == callback
                        if counts is None:
                            continue
                        assert word(0x3A9A18) == table_id
                        write(0x3AAFF0, 1)
                        dispatch_frame()
                        assert (word(0x3A6C48), word(0x3A6C4C)) == counts
                        if counts[0]:
                            assert word(0x3AAFF0) == 1 and word(SLOT + 4) == 0
                            assert all(word(ARRAY + cell*4) == 0 for cell in published_by_group[1])
                            assert word(ARRAY + actor_cell*4) == live_entries[actor_cell]
                            dispatch_frame()
                            assert word(SLOT) == 0xFFFF and word(SLOT + 4) == 10
                            # The failed base lookup skips the output copy. The active
                            # camera can publish the previous rendered cell on later ticks.
                            for _ in range(2):
                                default_camera_tick([361], 1, 361)
                            assert word(subject + 0x110) == 361
                            print("Two active default camera ticks retained the rendered ID after cell 361 retired.")
                        else:
                            assert all(word(ARRAY + cell*4) == obj for cell, obj in live_entries.items())
                        assert word(0x3AAFF0) == 2
                        assert word(tracker + 0x20) == word(actor + 0xE8) == 361
                        assert word(ARRAY + 361*4) == (0 if counts[0] else live_entries[361])
                        assert word(subject + 0x150) == word(0x38CED4) == 361
                    # The next frame enters phase 2 with camera ID 361 still cached.
                    run(0x29A188, 0x2FFA70, sp=STACK, s6=0x3B0000, s5=0x3A0000, s2=0)
                    assert get("ra") == 0x2982D8 and word(ARRAY + 361*4) == 0
                    assert word(subject + 0x150) == word(0x38CED4) == 361
                    # Phase 2's effects cleanup uses a manager with three pools. Supply one
                    # free entry to each and an empty effects table; there are no live callbacks.
                    effects = arena + 0x600000
                    effects_heap = effects + 0x10000
                    write(0x3732A8, effects)
                    write(0x3BB178, effects)
                    write(0x3732A4, effects_heap)
                    for offset, pool in ((0x300, 0x80000), (0x95C, 0x81000), (0x974, 0x82000)):
                        write(effects + offset, 1)
                        write(effects + offset + 8, effects + pool)
                    old_table = effects + 0x83000
                    write(0x3ADD08, old_table)
                    # The initializer accesses the original DMA channel registers as idle.
                    cpu.mem_map(0x10000000, 0x10000)
                    # EE MADD writes its low product-plus-accumulator into rd as well as LO.
                    assert word(0x2FD304) == 0x714B1800
                    cpu.mem_write(0x2FD304, struct.pack("<I", 0x714B0000))
                    product = cpu.hook_add(UC_HOOK_CODE, lambda *_: put(v1=get("lo")),
                                           begin=0x2FD308, end=0x2FD308)
                    run(0x2FFA70, 0x29DE38, a0=effects)
                    assert get("a0") == 0  # Empty table has no backing allocation.
                    run(get("ra"), 0x29DF48)
                    assert get("a0") == old_table
                    run(get("ra"), 0x29DE98)
                    assert get("a0") == 12
                    run(get("ra"), 0x29DED8, v0=effects + 0x84000)
                    assert get("a0") == 19 * 4
                    run(get("ra"), 0x2A6890, v0=effects + 0x84100)
                    cpu.hook_del(product)
                    cpu.mem_write(0x2FD304, struct.pack("<I", 0x714B1800))
                    cpu.mem_unmap(0x10000000, 0x10000)
                    assert string(get("a0")) == b"newsfx/CUTfx.txt" and get("ra") == 0x1EDF6C
                    # Reset the transfer rings before the two separately seeded parser fixtures.
                    fx_context = cpu.context_save()
                    write(0x3AD030, arena + 0x710000)
                    write(0x3AD034, arena + 0x714000)
                    call(0x2A0678)
                    write(0x3ACC0C, 16)
                    cpu.context_restore(fx_context)
                    run(0x2A6890, 0x29DDB0)
                    assert (get("a0"), get("a1")) == (64, 95627)
                    fx_buffer = effects + 0xA0000
                    run(get("ra"), 0x2A2328, v0=fx_buffer)
                    fx_desc = sends[-1][0]
                    fx_reply, fx_sector, fx_size, dest, fx_sum = struct.unpack(
                        "<5I", cpu.mem_read(fx_desc + 0x60, 20))
                    assert (fx_sector, fx_size, dest) == (1252787, 95627, fx_buffer)
                    if pfs_iop:
                        PfsWorker(iso, cpu, PACK // 2048).deliver(fx_desc, fx_reply)
                    else:
                        with iso.open("rb") as disc:
                            disc.seek(PACK + fx_sector*2048)
                            direct_size = fx_size & ~63
                            cpu.mem_write(fx_buffer, disc.read(direct_size))
                            cpu.mem_write(fx_reply, disc.read(fx_size - direct_size))
                        write(fx_reply + 0x40, fx_size - direct_size)
                        write(fx_reply + 0x44, 0)
                    run(0x2A2328, 0x1EDF6C)
                    assert get("v0") == fx_buffer and checksum_passes[-1] == (fx_sum, fx_sum)
                    assert word(subject + 0x150) == word(0x38CED4) == 361 and not word(ARRAY + 361*4)
                    print("Phase 2 cleared the empty effects pools and read CUTfx with camera cell 361 still cached")
                    # Resume at the filename branch with a supplied cutscene object. The prior
                    # view stops at effects cleanup; this control covers the separate archive read.
                    cutscene = 0xC90000
                    run(0x2983B4, 0x27DBE0, sp=STACK, s0=0x3B0000, s1=0x3B0000,
                        s4=0x3B0000, v0=cutscene)
                    assert string(get("a1")) == b"cutseq/mark7/xmlpack.bin" and get("a2") == 8
                    # Requests need their own 64-entry rings in this isolated fixture.
                    frame_context = cpu.context_save()
                    write(0x3AD030, arena + 0x710000)
                    write(0x3AD034, arena + 0x714000)
                    call(0x2A0678)
                    write(0x3ACC0C, 16)
                    cpu.context_restore(frame_context)
                    run(0x27DBE0, 0x29DDB0)
                    archive_size = get("a1")
                    assert get("a0") == 64 and 0 < archive_size < 0x100000
                    archive_buffer = arena + 0x600000
                    run(get("ra"), 0x2A2328, v0=archive_buffer)
                    desc = sends[-1][0]
                    archive_sector = word(desc + 0x64)
                    assert (word(desc + 0x68), word(desc + 0x6C)) == (archive_size, archive_buffer)
                    assert camera_headers[archive_sector][1:] == (archive_size, word(desc + 0x70))
                    archive_reply = word(desc + 0x60)
                    if pfs_iop:
                        PfsWorker(iso, cpu, PACK // 2048).deliver(desc, archive_reply)
                    else:
                        with iso.open("rb") as disc:
                            disc.seek(PACK + archive_sector*2048)
                            cpu.mem_write(archive_buffer, disc.read(archive_size))
                        write(archive_reply + 0x40, 0)
                        write(archive_reply + 0x44, 0)
                    run(0x2A2328, 0x27DCA8)
                    assert checksum_passes[-1] == (word(desc + 0x70), word(desc + 0x70))
                    assert string(archive_buffer) == b"CHARVIS"
                    header_pos = archive_buffer
                    for _ in range(9):
                        assert string(header_pos) == b"CHARVIS"
                        header_pos += 16 + word(header_pos + 8)
                    assert bytes(cpu.mem_read(header_pos, 48)) == camera_headers[archive_sector][0]
                    # Run the record loop from its first CHARVIS through the CAM_DAT stores.
                    run(0x27DCA8, 0x27DCDC)
                    assert get("s3") == header_pos
                    run(0x27DCDC, 0x27E1C4)
                    assert bytes(cpu.mem_read(cutscene + 0x1474, 8)) == bytes(cpu.mem_read(header_pos + 24, 8))
                    assert word(ARRAY + 361*4) == 0
                    assert word(subject + 0x150) == word(0x38CED4) == 361
                    # Phase 0 installs the streaming hold. Phase 4 calls the ordinary scheduler.
                    # Leave its other camera-read guards open on a positively identified retired cell.
                    put(sp=STACK)
                    call(0x270A40)
                    assert word(0x3A4330) == word(0x3A4368) == 1
                    write(0x391F84, 0)
                    write(0x3AB068, 0)
                    write(0x3AE33C, 1)
                    write(0x3A442C, 1)
                    write(0x3AAFF0, 4)
                    write(0x38CED4, 360)  # Distinguish a fresh publication from the prior cache.
                    def phase4_camera_guard():
                        run(0x29A188, 0x2712E4, sp=STACK, s6=0x3B0000, s5=0x3A0000, s2=0)
                        assert word(subject + 0x150) == 361 and word(ARRAY + 361*4) == 0
                    phase4_camera_guard()
                    run(0x2712E4, 0x27161C)
                    run(0x27161C, 0x298470)
                    assert word(0x38CED4) == 360
                    # Separate control: the game's release helper clears the hold, which lets the
                    # same scheduler republish the tracked ID without consulting cell residency.
                    call(0x270A80, sp=STACK)
                    assert word(0x3A4368) == 0
                    phase4_camera_guard()
                    run(0x2712E4, 0x213988)
                    assert get("ra") == 0x271308
                    run(0x213988, 0x271308)
                    assert get("v0") == word(0x38CED4) == 361 and word(ARRAY + 361*4) == 0
                    # In the actual teardown caller the release is followed immediately by
                    # the subject reset. The cached global changes at its next publication.
                    call(0x270A40, sp=STACK)
                    run(0x299EA0, 0x137F20, sp=STACK, v0=2)
                    assert get("a0") == subject and get("ra") == 0x299EC4
                    assert word(0x3A4368) == 0 and word(subject + 0x150) == 361
                    run(0x137F20, 0x299EC4)
                    assert word(tracker + 0x20) == word(actor + 0xE8) == 361
                    assert word(subject + 0x130) == 0 and word(subject + 0x150) == 0xFFFFFFFF
                    assert word(0x38CED4) == 361
                    call(0x213988, a0=subject)
                    assert word(0x38CED4) == 0xFFFFFFFF and word(ARRAY + 361*4) == 0
                    # The restored default mode's update at 13a940 is a no-op. The common
                    # camera tick copies its base tracker, then validates both source IDs.
                    assert word(subject + 0x1B0) == default_mode
                    assert word(word(default_mode + 0x50) + 0x24) == 0x13A940
                    assert word(actor + 0xE8) == word(tracker + 0x20) == 361
                    write(subject, 1)
                    write(subject + 0x2C0, 0)
                    cpu.mem_write(subject + 0xE0, bytes(cpu.mem_read(points, 16)))
                    for base_cell, expected_camera_id in ((361, 0xFFFFFFFF), (actor_cell, actor_cell)):
                        call(0x1C1FB8, a0=subject + 0x10, a1=points, a2=base_cell)
                        expected_reads = [361] if base_cell == 361 else [actor_cell, actor_cell]
                        default_camera_tick(expected_reads, int(base_cell == actor_cell), expected_camera_id)
                        assert word(subject + 0x110) == base_cell
                        assert word(actor + 0xE8) == word(tracker + 0x20) == 361
                    print(f"Default camera rejected retired 361 and republished its own resident source {actor_cell}")
                    print("Phase 4 skipped camera publication while held; the release control republished retired cell 361")
                    # The mission initializer has two source paths ahead of its mode switch.
                    # Save a real camera tracker through the store sequence in cutscene teardown.
                    call(0x1C1FB8, a0=subject + 0x10, a1=points, a2=actor_cell)
                    run(0x27E704, 0x27E760, sp=STACK, t0=0x3B0000, v1=context, s0=0x3A0000)
                    assert word(0x3AAE00) == actor_cell and word(0x3AAE20) == 1
                    # Keep the context actor in retired cell 361 with a different resident mirror.
                    write(actor + 0xE8, actor_cell)
                    assert word(context + 0x10) == actor and word(tracker + 0x20) == 361
                    for saved_flag, allow_saved, source_id in ((0, 1, 361), (1, 0, 361), (1, 1, actor_cell)):
                        write(0x3AAE20, saved_flag)
                        write(0x3AAE24, allow_saved)
                        run(0x296C94, 0x13AC58 if saved_flag and allow_saved else 0x170DE8,
                            sp=STACK, s3=owner)
                        if saved_flag and allow_saved:
                            assert (get("a0"), get("a1"), get("a2")) == (subject, 0x3AADF0, actor_cell)
                            run(0x13AC58, 0x296D10)
                        else:
                            assert get("a0") == actor
                            run(0x170DE8, 0x1C20B8)
                            assert get("a0") == get("a1") == subject + 0x10
                            assert word(subject + 0x30) == 361
                            run(0x1C20B8, 0x296D90)
                            assert get("v0") == 0
                            run(0x296D90, 0x296D9C)
                        assert word(subject + 0x30) == word(subject + 0x110) == source_id
                        assert word(tracker + 0x20) == 361 and word(actor + 0xE8) == actor_cell
                        # In the on-foot branch the mode's entry callback can replace either
                        # provisional source. Restore the initializer boundary after each probe.
                        mode_ram = bytes(cpu.mem_read(0x100000, 0xD00000))
                        mode_regs, mode_lanes = cpu.context_save(), high_lanes.copy()
                        # Compare the two attached-mode entries. Both the threshold and
                        # actor slot are controlled; the indexed vehicle has its own ID.
                        vehicle_pool = pool_backing
                        secondary_backing = 0x3000000
                        secondary_backing_size = 0x500000
                        cpu.mem_map(secondary_backing, secondary_backing_size)
                        for dimension, model_name in ((1000.0, b"REPLAY-CONTROL"), (1001.0, b"REPLAY-CONTROL"),
                                                      (1000.0, b"DDBUS")):
                            attached, vehicle, data = 0xD87000, 0xD80000, 0xD81000
                            asset, pose = 0xD83000, 0xD84000
                            write(owner + 0x114, 1)
                            write(actor + 0x1CC, attached)
                            write(attached + 0xF4, data)
                            write(actor + 0x230, 2)
                            write(0x3B7E90 + 2 * 4, vehicle)
                            write(vehicle + 0xF4, data)
                            write(vehicle + 0xF0, pose)
                            write(data + 0xC24, asset)
                            cpu.mem_write(data + 0x7E4, struct.pack("<f", dimension))
                            cpu.mem_write(asset + 0x40, model_name + b"\0")
                            cpu.mem_write(vehicle, bytes(cpu.mem_read(0x3AADE0, 0x30)))
                            write(vehicle + 0x20, 362)
                            if dimension == 1000.0:
                                # Original model names from the five-row table built by 0x13f1f0.
                                for index in range(5):
                                    row = 0xD85000 + 0x30 * index
                                    write(0x3D9EC8 + 4 * index, row)
                                    write(row, 0x35DF50 + 8 * index)
                                    write(row + 4, 0x3C5838)
                                mode = word(0x35D714)
                                write(mode + 0x7C, 0xD86000)
                                for offset in (0x170, 0x180, 0x198, 0x1A8):
                                    write(subject + offset, 0)
                                building_camera = True
                                if model_name != b"DDBUS":
                                    # Initialize the regular camera's 64 angular samples using the
                                    # original allocation sequence and its live input registers.
                                    entry_regs = cpu.context_save()
                                    run(0x1402C0, 0x14038C, v0=0x35DE58, v1=0x35DE60, a1=0x360000,
                                        a0=8, t0=64, t4=8)
                                    cpu.context_restore(entry_regs)
                                    assert word(0x35DE58) == 64 and word(0x35DE5C)
                                run(get("pc"), 0x13B3B0)
                                assert (get("a0"), get("a1"), get("a2")) == (mode, subject, 1)
                                run(0x13B3B0, 0x1C1F80)
                                assert get("a1") == vehicle and word(mode + 0x60) == vehicle
                                run(0x1C1F80, 0x13BA50)
                                assert word(subject + 0x30) == word(subject + 0x110) == 362
                                building_camera = False
                            else:
                                run(get("pc"), 0x13E498)
                                assert (get("a0"), get("a1")) == (word(0x35D724), subject)
                                run(0x13E498, 0x139A14)
                                assert word(subject + 0x30) == word(subject + 0x110) == source_id
                            # Change only the vehicle ID after entry. Follow the first
                            # movement lookup in the ordinary one-substep camera tick.
                            changed_vehicle_id = actor_cell if source_id == 361 else 361
                            write(vehicle + 0x20, changed_vehicle_id)
                            assert word(0x3741FC) == 0x3C888889  # 1/60 second
                            if dimension == 1000.0:
                                run(0x13BA50, 0x139A14)
                                named = model_name == b"DDBUS"
                                assert word(0x35DE2C) == int(named) and word(subject + 0x30) == 362
                                if not named:
                                    # Control dynamic traffic independently of resident cell geometry.
                                    write(0x3AED5C, 0xD88000)
                                    cpu.mem_write(0xD88000, bytes(34 * 0x100))
                                    write(subject + 0x150, 362)
                                    write(0x38CED4, 362)
                                    assert word(subject + 0x130) == 1 and word(ARRAY + 362 * 4)
                                run(0x139140, 0x13C5A8, a0=subject, sp=STACK, ra=RETURN)
                                if named:
                                    # Keep the same missing vehicle ID and vary only the
                                    # tracker validity word at a controlled lookup position.
                                    write(vehicle, saved_flag)
                                    write(vehicle + 0x20, 361)
                                    cpu.mem_write(pose + 0x50, bytes(cpu.mem_read(points, 16)))
                                    run(0x13C5A8, 0x1C1F80)
                                    assert get("a1") == vehicle
                                    if not saved_flag:
                                        run(0x1C1F80, 0x206068)
                                        assert get("a0") == pose + 0x50
                                        run(0x206068, get("ra"))
                                        assert get("v0") == word(ARRAY + 362 * 4) != 0
                                    run(get("pc"), 0x1C20B8)
                                    lookup_id = 361 if saved_flag else 362
                                else:
                                    run(0x13C5A8, 0x13C998)
                                    run(0x13C998, 0x1C1F80)
                                    assert get("a1") == vehicle
                                    run(0x1C1F80, 0x1C20B8)
                                    lookup_id = changed_vehicle_id
                            else:
                                run(0x139140, 0x13E4A8, a0=subject, sp=STACK, ra=RETURN)
                                run(0x13E4A8, 0x138060)
                                assert get("a0") == subject and get("a2") == 1
                                run(0x138060, 0x1C1F80)
                                assert get("a1") == subject + 0x10
                                run(0x1C1F80, 0x1C20B8)
                                lookup_id = source_id
                            move_target = get("a0")
                            pre_move = bytes(cpu.mem_read(move_target, 0x30))
                            rendered_before = word(subject + 0x150)
                            run(0x1C20B8, 0x206688)
                            assert get("a0") == lookup_id
                            run(0x206688, get("ra"))
                            assert get("v0") == word(ARRAY + lookup_id * 4)
                            assert bool(get("v0")) == (lookup_id in (362, actor_cell))
                            if dimension > 1000.0:
                                move_return = 0x1C23D0
                            else:
                                move_return = 0x13C8C0 if named else 0x13CDF0
                            run(get("pc"), move_return)
                            assert get("v0") == int(lookup_id != 361)
                            if lookup_id == 361:
                                assert bytes(cpu.mem_read(move_target, 0x30)) == pre_move
                            if dimension > 1000.0:
                                if lookup_id == 361:
                                    run(move_return, 0x1380AC)
                                    assert word(subject + 0x64) == 1
                                    run(0x1380AC, 0x1390B4)  # Restore base and retry the smoothed position.
                                    assert word(subject + 0x30) == 361 and word(subject + 0x64) == 1
                                    run(0x1390B4, RETURN)
                                    assert word(subject + 0x110) == 361
                                    assert word(subject + 0x150) == rendered_before
                                else:
                                    run(move_return, 0x1CD530)  # Resident target enters collision processing.
                                    assert get("a1") == subject + 0x10
                            elif named:
                                assert move_target == subject + 0x10
                                run(move_return, 0x13C8CC)  # Copy the base even when movement failed.
                                assert word(subject + 0x30) == word(subject + 0x110) == lookup_id
                                run(0x13C8CC, RETURN)
                                expected_rendered = rendered_before if lookup_id == 361 else lookup_id
                                assert word(subject + 0x150) == expected_rendered
                            else:
                                assert move_target == get("sp") + 0xA0
                                assert word(move_target + 0x20) == lookup_id
                                assert word(subject + 0x30) == word(subject + 0x110) == 362
                                assert word(subject + 0x150) == rendered_before
                                run(move_return, 0x13D734)
                                assert get("s2") == subject + 0x10 and get("a1") == move_target
                                run(0x13D734, 0x13D744)
                                assert word(subject + 0x30) == lookup_id
                                run(0x13D744, 0x13D74C)
                                assert get("v0") == int(lookup_id != 361)
                                run(0x13D74C, 0x13D758)
                                assert word(subject + 0x30) == word(subject + 0x110) == lookup_id
                                assert word(subject + 0x150) == word(0x38CED4) == 362
                                run(0x13D758, 0x1394FC)
                                assert get("a0") == lookup_id
                                if lookup_id == 361:
                                    run(0x1394FC, 0x139548)  # The failed base lookup skips publication.
                                    rendered_id = 362
                                else:
                                    run(0x1394FC, 0x139534)
                                    assert get("a0") == lookup_id and word(subject + 0x150) == 362
                                    run(0x139534, 0x1395F4)
                                    run(0x1395F4, 0x1C1FF8)
                                    assert (get("a0"), get("a1")) == (subject + 0x130, subject + 0xF0)
                                    rendered_id = lookup_id
                                run(get("pc"), RETURN)
                                assert word(subject + 0x150) == rendered_id and word(0x38CED4) == 362
                                run(0x213988, 0x2139FC, a0=subject, sp=STACK, ra=RETURN)
                                assert get("v0") == rendered_id and word(0x38CED4) == 362
                                run(0x2139FC, RETURN)
                                assert get("v0") == word(0x38CED4) == rendered_id
                                # The scheduler calls the reader again, then uses its return.
                                run(0x2710E0, 0x213988, sp=STACK, ra=RETURN)
                                assert get("ra") == 0x271308
                                run(0x213988, 0x271308)
                                assert get("v0") == word(0x38CED4) == rendered_id
                                assert word(0x3A4330) == 1 and word(0x3A9A00) == 0
                                branch_regs = cpu.context_save()
                                branch_lanes = high_lanes.copy()
                                branch_ram = bytes(cpu.mem_read(0x100000, 0xD00000))
                                run(0x271308, 0x26F1E0)
                                assert (get("ra"), get("a0"), get("a1")) == (0x2715D0, 1, 361)
                                cpu.mem_write(0x100000, branch_ram)
                                cpu.context_restore(branch_regs)
                                high_lanes[:] = branch_lanes
                                del branch_ram
                                # With active streaming and gameplay, the same reader return
                                # chooses a different resident group through the disc map.
                                write(0x3A4330, 2)
                                write(0x3A9A00, 2)
                                run(0x271308, 0x26F1E0)
                                selected = 3 if rendered_id == actor_cell else 2
                                assert (get("ra"), get("a0"), get("a1")) == (0x271524, selected, rendered_id)
                                assert cell_group(rendered_id) == selected
                                run(0x26F1E0, 0x26FA54)
                                assert word(word(get("sp") + 0x24C)) == selected
                                assert word(get("sp") + 0x220) == 0x7FFFFFFF
                                priority = {word(SLOT + 28*i) & 0xFFFF: SLOT + 28*i + 8 for i in range(8)}
                                assert word(priority[selected]) == 0x80000000
                                run(0x26FA54, 0x26FB08)
                                assert word(priority[selected]) == 0x7FFFFFFF
                                other_group = 2 if selected == 3 else 3
                                assert word(priority[other_group]) != 0x7FFFFFFF
                                # Retirement edits objects in the group buffers outside the main RAM snapshot.
                                group_arena = bytes(cpu.mem_read(arena, 0x800000))
                                ee_scratch = bytes(cpu.mem_read(0x70000000, 0x4000))
                                send_count, prior_request = len(sends), request.copy()
                                old_group, slot_index, score, cell_count = (
                                    (2, 1, -245, 17) if selected == 3 else (94, 6, -4, 10)
                                )
                                victim_slot = SLOT + 0x1C * slot_index
                                removed = published_by_group[old_group]
                                assert len(removed) == cell_count and all(word(ARRAY + cell*4) for cell in removed)
                                assert word(victim_slot) == old_group and word(victim_slot + 4) == 9
                                run(0x26FB08, 0x2703E8)
                                assert get("a0") == victim_slot
                                run(0x2703E8, 0x26E050)
                                assert (get("a0"), get("a1") & 0xFFFFFFFF) == (1, score & 0xFFFFFFFF)
                                assert word(victim_slot) == 0 and word(victim_slot + 4) == 0
                                assert all(word(ARRAY + cell*4) == 0 for cell in removed)
                                run(0x26E050, RETURN)
                                assert len(sends) == send_count + 1 and request["path"] == r"bigfiles\1.big"
                                assert request["user"] == victim_slot and request["callback"] == 0x26DEB8
                                assert word(victim_slot) == 1 and word(victim_slot + 4) == 4
                                assert (word(0x3A4334), word(0x3A4338), word(0x3A4340)) == (1, 0, 100)
                                assert word(ARRAY + rendered_id*4) and word(SLOT + 4) == 10
                                prior_payload, prior_buffer = active_payload, active_buffer
                                prior_copies = transform_copies
                                observations = (*observed2, callbacks, checksum_passes)
                                prior_lengths = [len(seq) for seq in observations]
                                group_slot, byte_count = receive_requested_group(slot_index, 1)
                                assert group_slot == victim_slot and active_payload == transfer
                                assert byte_count == len(transfer) == 523952
                                assert callbacks[prior_lengths[-2]:] == [(active_buffer, byte_count, victim_slot)]
                                assert checksum_passes[prior_lengths[-1]:] == [(0x66BDBE6E, 0x66BDBE6E)]
                                assert word(victim_slot + 4) == 5 and word(0x3A4334) == 0xFFFFFFFF
                                assert word(ARRAY + 361*4) == word(ARRAY + 360*4) == 0
                                call(0x2701B0)
                                assert word(victim_slot + 4) == 6 and word(victim_slot + 0x14) == active_buffer
                                assert word(victim_slot + 0x18) == byte_count
                                run(0x2701B0, 0x2702A4, sp=STACK, ra=RETURN)
                                first_object = get("s0")
                                assert word(first_object) == 361 and get("v0") == ARRAY + 361*4
                                assert word(ARRAY + 361*4) == 0
                                run(0x2702A4, 0x1F64D0)  # The delay slot publishes the reconstructed cell.
                                assert word(ARRAY + 361*4) == first_object and word(ARRAY + 360*4) == 0
                                assert word(subject + 0x150) == word(0x38CED4) == rendered_id
                                # A completed read leaves -1 while the original parser is still publishing.
                                order = published_by_group[1]
                                run(0x1F64D0, RETURN)
                                assert publications[prior_lengths[0]:] == order[:2] == [361, 360]
                                assert word(0x3A4334) == 0xFFFFFFFF and word(victim_slot + 4) == 6
                                next_group, next_index = (9, 2) if selected == 3 else (8, 7)
                                next_slot = SLOT + 0x1C * next_index
                                pending_writes = []
                                def observe_pending(_uc, _access, _addr, _size, value, _data):
                                    pending_writes.append((get("pc"), value & 0xFFFFFFFF))
                                watch = cpu.hook_add(UC_HOOK_MEM_WRITE, observe_pending,
                                                     begin=0x3A4334, end=0x3A4334)
                                try:
                                    run(0x2710E0, 0x271504, sp=STACK, ra=RETURN)
                                    assert get("v0") & 0xFFFFFFFF == 0xFFFFFFFF
                                    run(0x271504, 0x26F1E0)
                                    assert (get("a0"), get("a1")) == (selected, rendered_id)
                                    run(0x26F1E0, 0x2703E8)
                                    assert get("a0") == next_slot
                                    run(0x2703E8, 0x26E050)
                                    assert get("a0") == next_group
                                    run(0x26E050, RETURN)
                                    assert request["path"] == rf"bigfiles\{next_group}.big" and request["user"] == next_slot
                                    assert word(next_slot) == next_group and word(next_slot + 4) == 4
                                    assert publications[prior_lengths[0]:] == order[:4]
                                    # Leave this second reply outstanding. The positive ID bypasses
                                    # ranking, but the original end-of-frame parser keeps running.
                                    assert len(order) == 23
                                    for count in range(4, len(order), 2):
                                        run(0x2710E0, 0x271504, sp=STACK, ra=RETURN)
                                        assert get("v0") == next_group
                                        run(0x271504, 0x27161C)
                                        run(0x27161C, RETURN)
                                        assert publications[prior_lengths[0]:] == order[:count + 2]
                                finally:
                                    cpu.hook_del(watch)
                                assert pending_writes == [(0x26E174, next_group)]
                                assert len(sends) == send_count + 2 and word(0x3A4334) == next_group
                                assert word(victim_slot + 4) == 9 and word(next_slot + 4) == 4
                                # Deliver the second reply on the tick after group 1 becomes ready.
                                _, next_size, next_checksum = stage_requested_group(next_index, next_group)
                                assert word(0x3A4334) == next_group and word(next_slot + 4) == 4
                                run(0x2710E0, 0x2A2328, sp=STACK, ra=RETURN)
                                assert get("a0") == 1 and get("ra") == 0x271138
                                run(0x2A2328, 0x26DEB8)
                                assert (get("a0"), get("a1"), get("a2")) == (active_buffer, next_size, next_slot)
                                assert checksum_passes[-1] == (next_checksum, next_checksum)
                                assert word(0x3A4334) == next_group
                                run(0x26DEB8, 0x271138)
                                assert get("v0") == 0 and word(next_slot + 4) == 5
                                assert word(0x3A4334) == 0xFFFFFFFF
                                run(0x271138, 0x27118C)
                                assert word(0x3A4334) == 0xFFFFFFFF
                                run(0x27118C, 0x271504)
                                assert get("v0") == word(0x3A4334) == 0
                                run(0x271504, 0x26F1E0)
                                assert (get("a0"), get("a1")) == (selected, rendered_id)
                                if selected == 3:
                                    third_slot = SLOT + 4 * 0x1C
                                    run(0x26F1E0, 0x2703E8)
                                    assert get("a0") == third_slot and word(third_slot) == 57
                                    run(0x2703E8, 0x26E050)
                                    assert get("a0") == 5 and word(third_slot) == 0
                                    run(0x26E050, RETURN)
                                    third_path, callback, pending, secondary = r"bigfiles\5.big", 0x26DEB8, 5, 0
                                else:
                                    third_slot = 0x3A45B8 + 4 * 0x1C
                                    run(0x26F1E0, 0x26FEFC)  # All eight primary slots still occupied.
                                    assert get("a1") == 8 and word(0x3A4334) == 0
                                    # The retail boot initializes a separate texture streaming arena.
                                    write(0x3A44B8, secondary_backing)
                                    run(0x26FEFC, 0x26DEF0)
                                    assert get("a0") == 17
                                    run(0x26DEF0, RETURN)
                                    third_path, callback, pending, secondary = r"tegfiles\17.teg", 0x26DE80, 0, 17
                                    assert request["buffer"] == secondary_backing + 4 * 0x80000
                                assert len(sends) == send_count + 3 and request["path"] == third_path
                                assert request["callback"] == callback and request["user"] == third_slot
                                assert word(third_slot + 4) == 4 and word(next_slot + 4) == 6
                                assert word(next_slot + 0x14) == active_buffer and word(next_slot + 0x18) == next_size
                                assert (word(0x3A4334), word(0x3A4338)) == (pending, secondary)
                                assert publications[prior_lengths[0]:] == order
                                for seq, previous_length in zip(observations, prior_lengths):
                                    del seq[previous_length:]
                                active_payload, active_buffer = prior_payload, prior_buffer
                                transform_copies = prior_copies
                                cpu.mem_write(arena, group_arena)
                                cpu.mem_write(0x70000000, ee_scratch)
                                del group_arena, ee_scratch
                                del sends[send_count:]
                                request.clear()
                                request.update(prior_request)
                            pool_backing = vehicle_pool
                            cpu.mem_write(0x100000, mode_ram)
                            cpu.context_restore(mode_regs)
                            high_lanes[:] = mode_lanes
                        write(owner + 0x114, 0)
                        run(get("pc"), 0x143650)
                        on_foot_mode = word(0x35D710)
                        assert (get("a0"), get("a1"), get("a2")) == (on_foot_mode, subject, 1)
                        assert get("ra") == 0x139A14 and word(subject + 0x1B0) == on_foot_mode
                        assert word(subject + 0x30) == word(subject + 0x110) == source_id
                        run(0x143650, 0x143760)
                        assert word(on_foot_mode + 0x64) == actor and word(0x3AAE20) == saved_flag
                        assert word(subject + 0x30) == word(subject + 0x110) == 361
                        assert word(0x3AAE00) == actor_cell and word(ARRAY + 361*4) == 0
                        cpu.mem_write(0x100000, mode_ram)
                        cpu.context_restore(mode_regs)
                        high_lanes[:] = mode_lanes
                        del mode_ram
                        cpu.mem_unmap(secondary_backing, secondary_backing_size)
                    print("Missing vehicle camera moves preserved rendered cell 398. DDBUS recovery rendered 362.")
                    print("Active streaming gave group 3 or 2 top priority. Startup used group 1 in both cases.")
                    print("The next reply released the primary guard. Cell 398 requested group 5, and 362 requested texture archive 17.")
                    print("Group 1 finished all 23 cell publications while the next group request remained outstanding.")
                    print("Both replacement slots verified group 1 and published cell 361 before cell 360.")
                    print("Both streaming steps requested group 1. Camera cell 398 retired group 2, and 362 retired group 94.")
                    print("Regular vehicle tick rendered 398 or retained 362. The gameplay reader then stored the rendered ID.")
                    print("DDBUS update recovered cell 362 from the vehicle pose only with an invalid tracker")
                    print("First vehicle tick looked up the updated vehicle ID or the preserved camera ID by mode")
                    print("Attached mode entry copied vehicle cell 362 at 1000; above 1000 it preserved the initial cell")
                    print("On-foot mode copied actor cell 361 after both mission camera source paths")
                    print(f"Mission setup copied retired actor primary 361 or restored saved camera cell {actor_cell}")
                    print("Campaign cutscene ID 11 kept all slots; ID 8 retired camera group 1 and reserved slot 0")
                    cpu.mem_unmap(arena, 0x800000)
                    pool_limit = BUFFER
                    for seq, original_len in zip(observed2, lengths2):
                        del seq[original_len:]
                    pool_backing, transform_copies = pool2, copies2
                    active_payload, active_buffer = transfer, BUFFER
            cpu.mem_write(0x100000, saved_ram)
            cpu.context_restore(saved_cpu)
            high_lanes[:] = saved_lanes
            del sends[before:]
            request.clear()
            request.update(saved_request)
            first_obj = word(ARRAY + 4 * expected[0])
            handle = word(first_obj + 8)
            assert word(handle + 0x84) == handle + 0x80
            write(handle + 0x84, 0)
            call(0x2703E8, a0=SLOT)
            assert get("v0") == 0 and word(SLOT + 4) == 0xFFFFFFFF
            assert all(word(ARRAY + ident * 4) == 0 for ident in expected)
            assert all(word(entry) != 0 for entry in first_images + second_images)
            current = word(0x3A4360)
            queued = []
            while current:
                assert len(queued) < len(expected)
                queued.append(word(current + 0x18))
                current = word(current + 0x10)
            assert set(queued) == set(expected) and len(queued) == len(expected)
            write(handle + 0x84, handle + 0x80)
            run(0x2711E0, 0x271230)
            assert get("v0") == 1 and word(SLOT + 4) == 0 and word(SLOT) == 0
            assert word(0x3A4360) == 0 and word(0x3A4364) == 0
            assert all(word(entry) == 0 for entry in first_images + second_images)
            print("Retired", len(queued), "cells after releasing the blocked scene handle;", transform_copies, "instance matrix copies")
        else:
            call(0x275B20, a0=BUFFER)
            assert all(word(entry) == 0 for entry in first_images)
            assert all(word(entry) != 0 for entry in second_images)
            call(0x275B20, a0=BUFFER + len(c361))
            assert all(word(entry) == 0 for entry in second_images)
            print("Image registration and cleanup: 21 entries in cell 361 and 22 in cell 360")
            print("Cold group 1 published 361 then 360 in one update; reciprocal portal links verified")
    else:
        # Stop upon entering post-publication helper, after the JAL delay-slot store.
        run(0x2701E8, 0x1F64D0, s1=SLOT, s6=1)
        assert word(OBJECT) == 361 and word(SLOT + 0x14) == BUFFER + len(c361)
        assert observe("published") == OBJECT
        run(0x2704E0, 0x270504, v1=0x390000, s0=OBJECT)
        assert observe("retirement store") == 0
    assert {
        0x2715C8,
        0x26FF40,
        0x2A1474,
        0x2A2998,
        0x2A29EC,
        0x2A2A00,
        0x2A2198,
        0x2A22B0,
        0x2A22C0,
        0x2A22D0,
        0x26E128,
        0x26E170,
        0x26DEC4,
        0x270218,
        0x274400,
        0x274A98,
        0x2702A8,
        0x274E60,
    } <= visited
    assert cold_pair or 0x270500 in visited
    print(
        f"requested {request['path']}; supplied {size} bytes from sector {sector} relative to PACK_EE.PAK"
    )

    if not (cold_pair or retry_control or scene or pfs_iop):
        # Separate baseline fixture. Initialize the actual pair of rings, then
        # run the retail main-loop store that enables nonblocking submission.
        cpu.mem_write(SLOT, bytes(8 * 0x1C))
        call(0x2A0678)
        write(0x3ACC0C, 16)
        run(0x29A114, 0x29A120)
        assert word(0x3AB0A0) == 1
        sends.clear()
        rpc_busy = True
        for i in range(8):
            call(0x26E050, a0=i+1, a1=100+i)
            assert word(SLOT + i*0x1C) == i+1 and word(SLOT + i*0x1C + 4) == 4
            assert word(reply + i*128 + 0x44) == 0xFFFFFFFF
        slots = bytes(cpu.mem_read(SLOT, 8*0x1C))
        call(0x26E050, a0=9, a1=200)
        call(0x2A1CA8)
        assert get("v0") == 8 and bytes(cpu.mem_read(SLOT, 8*0x1C)) == slots
        run(0x29A144, 0x29A14C)
        assert not sends
        rpc_busy = False
        for i in range(8):
            run(0x29A144, 0x29A14C)
            assert len(sends) == i+1 and sends[-1] == (descriptor + i*128, 0x70)
            assert word(reply + i*128 + 0x44) == 0xFFFFFFFE

        def submit_small_read():
            call(0x2A2580, a0=1, a1=64, a2=BUFFER, a3=0, t0=0, t1=0, t2=0, t3=0)
            return get("v0") & 0xFFFFFFFF

        for i in range(8, 64):
            assert submit_small_read() == (64+i)*64 + i
        pending = word(0x3AD03C)
        assert submit_small_read() == 0xFFFFFFFE and len(sends) == 64
        assert word(0x3AD044) == 128 and word(0x3AD03C) == pending
        # Queue 13 more generations in one entry, then require a backwards
        # wrap from index 13 to the only free entry at index 12.
        for generation, index in enumerate([31]*13 + [12], 128):
            write(reply + index*128 + 0x40, 0)
            write(reply + index*128 + 0x44, 0)
            call(0x2A1F60)
            assert word(reply + index*128 + 0x44) == 0xFFFFFFFA
            assert word(0x3AD03C) == pending - 64
            assert submit_small_read() == generation*64 + index
            assert sends[-1] == (descriptor + index*128, 0x70) and word(0x3AD03C) == pending
        print("Eight world slots and 64 RPC entries filled; retail frame pump dispatched one deferred read per call")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("iso", type=Path)
    ap.add_argument("inputs", type=Path)
    ap.add_argument("--retry-control",action="store_true", help="supply a one-bit payload error before a successful retry")
    ap.add_argument("--cold-pair", action="store_true", help="start both cells absent and execute one two-cell publication update")
    ap.add_argument("--pfs-iop", action="store_true", help="execute PFS.IRX and bridge CD and SIF hardware calls")
    ap.add_argument("--full-group", action="store_true", help="continue through all 23 group-1 cells")
    ap.add_argument("--scene", action="store_true", help="execute scene construction and, with --full-group, deferred retirement")
    ap.add_argument("--mission-ready", type=int, choices=(10, 11),
                    help="run the full scene replay to this mission's first successful phase-4 gate")
    args = ap.parse_args()
    replay(args.iso, args.inputs, args.retry_control, args.cold_pair, args.pfs_iop,
           args.full_group or bool(args.mission_ready), args.scene or bool(args.mission_ready), args.mission_ready)
