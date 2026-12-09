#!/usr/bin/env python3
"""检查页面里所有蓝牙 UUID 字面量是否符合 Chromium 的校验规则。

规则来源（chromium main）：
  third_party/blink/renderer/platform/wtf/uuid.h
    "A valid UUID is a string made out of 5 groups of lower case
     hexadecimal characters separated by hyphens, in the form 8-4-4-4-12."
  third_party/blink/renderer/platform/wtf/uuid.cc
    bool IsValidUuid(const String& uuid) {
      return base::Uuid::ParseLowercase(...).is_valid();
    }
  third_party/blink/renderer/modules/bluetooth/bluetooth_uuid.cc
    GetBluetoothUUIDFromV8Value() -> IsValidUuid(x) ? x : ""
  third_party/blink/renderer/modules/serial/serial.cc
    uuid 为空 -> ThrowTypeError("Invalid Bluetooth service class ID value.")

结论：大写十六进制 -> 校验失败 -> requestPort() 抛 TypeError。

运行: python3 tests/verify_uuids.py
"""
import re
import sys
import pathlib

# 8-4-4-4-12 形式，含大写字母即命中
UUID_RE = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
                     r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")

TARGETS = ["index.html", "diagnose.html"]


def is_valid_uuid(s: str) -> bool:
    """模拟 base::Uuid::ParseLowercase 的接受条件。"""
    if len(s) != 36:
        return False
    parts = s.split("-")
    if [len(p) for p in parts] != [8, 4, 4, 4, 12]:
        return False
    return all(c in "0123456789abcdef" for c in s.replace("-", ""))


def main() -> int:
    root = pathlib.Path(__file__).resolve().parent.parent
    failures = []
    checked = 0

    for name in TARGETS:
        path = root / name
        if not path.exists():
            failures.append((name, 0, "文件不存在"))
            continue
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for uuid in UUID_RE.findall(line):
                checked += 1
                if not is_valid_uuid(uuid):
                    reason = "含大写字母" if uuid != uuid.lower() else "格式非法"
                    failures.append((name, lineno, f"{uuid}  ({reason})"))

    for name, lineno, msg in failures:
        print(f"FAIL  {name}:{lineno}  {msg}")

    if checked == 0:
        print("FAIL  没有扫描到任何 UUID 字面量，检查正则是否失效")
        return 1

    status = "OK" if not failures else "FAILED"
    print(f"\n{status}  扫描 {checked} 个 UUID，{len(failures)} 个不合规")
    if failures:
        print("\n提示: 蓝牙 UUID 必须全小写，否则 Chromium 的 "
              "base::Uuid::ParseLowercase() 会拒绝，requestPort() 抛 TypeError。")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
