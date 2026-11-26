"""Minimal IPS patch writer / reader (the ROM is 1 MB, well under the 16 MB IPS limit)."""


def make_ips(old, new, path):
    assert len(old) == len(new)
    out = bytearray(b"PATCH")
    i, n = 0, len(old)
    while i < n:
        if old[i] == new[i]:
            i += 1
            continue
        j = i          # j = index after the last differing byte seen
        k = i
        while k < n and k - j <= 6:
            if old[k] != new[k]:
                j = k + 1
            k += 1
        end = j
        start = i
        while start < end:
            chunk = min(end - start, 0xFFFF)
            off = start
            if off == 0x454F46:  # would collide with the "EOF" marker
                off -= 1
                chunk += 1
            out += off.to_bytes(3, "big") + chunk.to_bytes(2, "big") + new[off:off + chunk]
            start = off + chunk
        i = end
    out += b"EOF"
    open(path, "wb").write(out)


def apply_ips(rom, path):
    p = open(path, "rb").read()
    assert p[:5] == b"PATCH", "not an IPS patch"
    rom = bytearray(rom)
    i = 5
    while p[i:i + 3] != b"EOF":
        off = int.from_bytes(p[i:i + 3], "big")
        size = int.from_bytes(p[i + 3:i + 5], "big")
        i += 5
        if size == 0:  # RLE
            run = int.from_bytes(p[i:i + 2], "big")
            val = p[i + 2]
            i += 3
            rom[off:off + run] = bytes([val]) * run
        else:
            rom[off:off + size] = p[i:i + size]
            i += size
    return bytes(rom)


def verify_ips(old, new, path):
    assert apply_ips(old, path) == new, "IPS verification failed"
