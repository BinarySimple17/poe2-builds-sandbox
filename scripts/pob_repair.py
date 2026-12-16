"""Try to repair a PoB code damaged in transit (single-character substitution).

  python -I F:/JAVA/POE2/scripts/pob_repair.py <file>
"""
import base64
import sys
import time
import zlib

ALPHABET = ("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_")


def decode(code):
    b = base64.urlsafe_b64decode(code + "=" * (-len(code) % 4))
    return zlib.decompressobj(), b


def try_code(code):
    try:
        obj, b = decode(code)
        out = obj.decompress(b)
        return obj.eof and out
    except Exception:
        return None


def main():
    path = sys.argv[1]
    code = open(path, encoding="utf-8").read().strip().rstrip("=")
    t0 = time.time()
    # locate the whole-stream failure first
    print("baseline:", "ok" if try_code(code) else "FAIL", round(time.time() - t0, 1))
    # 1) substitution
    found = []
    for i, ch in enumerate(code):
        for c in ALPHABET:
            if c == ch:
                continue
            cand = code[:i] + c + code[i + 1:]
            out = try_code(cand)
            if out:
                found.append((i, ch, c, out))
                print(f"SUBSTITUTION at {i}: {ch} -> {c} ({len(out)} bytes, {round(time.time()-t0,1)}s)")
                open(path + f".fixed{i}_{c}.xml", "wb").write(out)
        if found:
            break
    if found:
        return
    print("no single substitution; trying single-character deletion")
    for i in range(len(code)):
        cand = code[:i] + code[i + 1:]
        out = try_code(cand)
        if out:
            print(f"DELETION at {i}: {code[i]} ({len(out)} bytes, {round(time.time()-t0,1)}s)")
            open(path + f".del{i}.xml", "wb").write(out)
            return
    print("no single deletion either; elapsed", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
