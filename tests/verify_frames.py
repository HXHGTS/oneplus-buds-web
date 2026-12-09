#!/usr/bin/env python3
"""帧编解码自检：用欢律对虚拟 Buds Pro 2 实际发出的帧做回放，逐字节比对。

向量来源：欢律 117.6.6 (com.heytap.headset) 对 Bumble 模拟的 Buds Pro 2（catalog id 062014）
的实测发射帧，由 PairFree 项目的虚拟测试公开（GPL-3.0，此处仅取协议事实）。
本文件只保留命令号/序号/载荷这三个事实，未复制其代码或数据文件结构。

运行: python3 tests/verify_frames.py
"""
import sys

# (命令号, 序号, 载荷hex, 期望整帧hex)
VECTORS = [
    ("0100", 0, "", "aa0700000001000000"),
    ("0102", 1, "ffff", "aa0900000201010200ffff"),
    ("0106", 2, "", "aa0700000601020000"),
    ("010b", 3, "", "aa0700000b01030000"),
    ("0103", 4, "", "aa0700000301040000"),
    ("0101", 5, "0002", "aa09000001010502000002"),
    ("0200", 8, "", "aa0700000002080000"),
    ("010c", 10, "0101", "aa0900000c010a02000101"),
    ("010c", 12, "0401", "aa0900000c010c02000401"),
    ("0401", 17, "0101010206", "aa0c000001041105000101010206"),
    ("0108", 20, "020301", "aa0a00000801140300020301"),
    ("0404", 21, "010104", "aa0a00000404150300010104"),
    ("0406", 25, "03", "aa080000060419010003"),
    ("0403", 33, "0601", "aa09000003042102000601"),
    # 最长的一条：11 字节载荷，练 varint 与 plen
    ("010d", 36, "0a05040b0c0f1118061d1c", "aa1200000d01240b000a05040b0c0f1118061d1c"),
]


def encode(cmd, seq, payload=b""):
    body = bytes([cmd & 0xFF, (cmd >> 8) & 0xFF, seq & 0xFF,
                  len(payload) & 0xFF, (len(payload) >> 8) & 0xFF]) + payload
    total = 2 + len(body)
    varint, v = [], total
    while True:
        varint.append(v & 0x7F)
        v >>= 7
        if v == 0:
            break
    for i in range(len(varint) - 1):
        varint[i] |= 0x80
    return bytes([0xAA]) + bytes(varint) + bytes([0x00, 0x00]) + body


def decode(buf):
    if len(buf) < 4 or buf[0] != 0xAA:
        return None
    i, length, shift = 1, 0, 0
    while True:
        if i >= len(buf):
            return None
        b = buf[i]
        i += 1
        length |= (b & 0x7F) << shift
        shift += 7
        if not b & 0x80:
            break
    total = i + length
    if len(buf) < total:
        return None
    ctrl = buf[i]
    start = i + 2 + (0 if (ctrl & 3) == 0 else 1)  # 分片包多一个 fragment 字节
    inner = buf[start:total]
    if len(inner) < 5:
        return None
    return {
        "cmd": inner[0] | (inner[1] << 8),
        "seq": inner[2],
        "payload": inner[5:5 + (inner[3] | (inner[4] << 8))],
        "consumed": total,
    }


def main():
    ok, failures = 0, []
    for cmd_hex, seq, payload_hex, expect_hex in VECTORS:
        cmd = int(cmd_hex, 16)
        payload = bytes.fromhex(payload_hex)
        expect = bytes.fromhex(expect_hex)

        got = encode(cmd, seq, payload)
        parsed = decode(expect)

        problems = []
        if got != expect:
            problems.append(f"编码不符 期望 {expect.hex()} 实得 {got.hex()}")
        if parsed is None:
            problems.append("解码失败")
        else:
            if parsed["cmd"] != cmd:
                problems.append(f"cmd 不符 {parsed['cmd']:#06x}")
            if parsed["seq"] != seq:
                problems.append(f"seq 不符 {parsed['seq']}")
            if parsed["payload"] != payload:
                problems.append(f"载荷不符 {parsed['payload'].hex()}")
            if parsed["consumed"] != len(expect):
                problems.append(f"消费长度不符 {parsed['consumed']}")

        if problems:
            failures.append((cmd_hex, payload_hex, problems))
        else:
            ok += 1

    for cmd_hex, payload_hex, problems in failures:
        print(f"FAIL  {cmd_hex} : {payload_hex or '(空载荷)'}")
        for p in problems:
            print(f"      {p}")

    total = len(VECTORS)
    print(f"\n{'OK' if not failures else 'FAILED'}  {ok}/{total} 通过")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
