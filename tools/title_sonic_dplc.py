#!/usr/bin/env python3
"""Build the title screen Sonic for per-frame tile loading (DPLC).

Takes the original Nemesis art and sprite mappings and writes:
  artkospm/Title Screen Sonic.kospm      the same art, Kosinski+ moduled
  _maps/Title Screen Sonic.asm           mappings with tiles renumbered per frame
  _maps/Title Screen Sonic - DPLC.asm    which art tiles each frame loads

The art itself keeps its original order (no duplicated tiles). For each frame
the tiles its pieces use are gathered into runs, loaded one after another at
ArtTile_Title_Sonic, and the pieces are pointed at their new places.

Usage: title_sonic_dplc.py <repo root> <original .nem> <original mappings .asm>
"""
import re, sys, os

# ---------------------------------------------------------------- Nemesis
def nem_decompress(data):
    hdr = (data[0] << 8) | data[1]
    xor_mode = hdr & 0x8000
    ntiles = hdr & 0x7FFF
    pos = 2
    codes = {}
    nyb = 0
    while True:
        b = data[pos]; pos += 1
        if b == 0xFF:
            break
        if b & 0x80:
            nyb = b & 0x0F
            b = data[pos]; pos += 1
        rep = ((b >> 4) & 7) + 1
        ln = b & 0x0F
        code = data[pos]; pos += 1
        codes[(ln, code)] = (nyb, rep)
    # bit reader
    bitpos = pos * 8
    def bit():
        nonlocal bitpos
        v = (data[bitpos >> 3] >> (7 - (bitpos & 7))) & 1
        bitpos += 1
        return v
    total = ntiles * 64          # nybbles
    out_nyb = []
    while len(out_nyb) < total:
        code = 0; ln = 0
        while True:
            code = (code << 1) | bit(); ln += 1
            if ln == 6 and code == 0x3F:
                rep = 0
                for _ in range(3): rep = (rep << 1) | bit()
                v = 0
                for _ in range(4): v = (v << 1) | bit()
                out_nyb += [v] * (rep + 1)
                break
            if (ln, code) in codes:
                v, rep = codes[(ln, code)]
                out_nyb += [v] * rep
                break
            if ln > 8:
                raise ValueError("bad Nemesis code")
    out_nyb = out_nyb[:total]
    rows = []
    for i in range(0, total, 8):
        r = 0
        for n in out_nyb[i:i + 8]: r = (r << 4) | n
        rows.append(r)
    if xor_mode:
        prev = 0
        for i in range(len(rows)):
            prev ^= rows[i]; rows[i] = prev
    return b''.join(r.to_bytes(4, 'big') for r in rows)

# ---------------------------------------------------------------- Kosinski+
class _Writer:
    def __init__(self):
        self.out = bytearray(); self.desc = None; self.nbits = 0
    def bit(self, v):
        if self.desc is None or self.nbits == 8:
            self.desc = len(self.out); self.out.append(0); self.nbits = 0
        if v: self.out[self.desc] |= 0x80 >> self.nbits
        self.nbits += 1
    def byte(self, v):
        self.out.append(v & 0xFF)

def kosplus_compress(src):
    w = _Writer(); i = 0; n = len(src)
    while i < n:
        best_len, best_off = 0, 0
        lo = max(0, i - 0x2000)
        maxlen = min(264, n - i)
        for j in range(i - 1, lo - 1, -1):
            if src[j] != src[i]: continue
            l = 1
            while l < maxlen and src[j + l] == src[i + l]: l += 1
            if l > best_len or (l == best_len and False):
                best_len, best_off = l, i - j
                if l == maxlen: break
        if best_len >= 2 and best_off <= 256 and best_len <= 5:
            w.bit(0); w.bit(0); w.byte(0x100 - best_off)
            c = best_len - 2
            w.bit(c >> 1); w.bit(c & 1)
        elif best_len >= 3:
            off = (0x10000 - best_off) & 0x1FFF   # 13-bit two's complement
            w.bit(0); w.bit(1)
            if best_len <= 9:
                w.byte(((off >> 5) & 0xF8) | (10 - best_len)); w.byte(off & 0xFF)
            else:
                w.byte((off >> 5) & 0xF8); w.byte(off & 0xFF); w.byte(best_len - 9)
        else:
            best_len = 1
            w.bit(1); w.byte(src[i])
        i += best_len
    w.bit(0); w.bit(1); w.byte(0xF0); w.byte(0x00); w.byte(0x00)   # end of stream
    return bytes(w.out)

def kosplus_decompress(data, pos=0, out=None):
    """Mirror of KosPlusDec, for checking. Returns (output, new position)."""
    out = bytearray() if out is None else out
    st = {'pos': pos, 'd': 0, 'n': 0}
    def bit():
        if st['n'] == 0:
            st['d'] = data[st['pos']]; st['pos'] += 1; st['n'] = 8
        st['n'] -= 1
        v = (st['d'] >> 7) & 1; st['d'] = (st['d'] << 1) & 0xFF
        return v
    def byte():
        v = data[st['pos']]; st['pos'] += 1; return v
    while True:
        if bit():
            out.append(byte()); continue
        if not bit():
            off = byte() - 0x100
            c = 2 + 2 * bit(); c += bit()
        else:
            hi = byte(); lo = byte()
            off = (0xE000 | ((hi & 0xF8) << 5) | lo) - 0x10000
            if hi & 7:
                c = 10 - (hi & 7)
            else:
                c = byte()
                if c == 0: return out, st['pos']
                c += 9
        for _ in range(c): out.append(out[off])

def kosplus_moduled(src):
    out = bytearray(len(src).to_bytes(2, 'big'))
    for m in range(0, len(src), 0x1000):
        out += kosplus_compress(src[m:m + 0x1000])
    return bytes(out)

def kosplus_moduled_decompress(data):
    size = (data[0] << 8) | data[1]
    hi, lo = size >> 12, size & 0xFFF
    count = hi + (0 if lo else -1) + 1
    out = bytearray(); pos = 2
    for _ in range(count):
        _, pos = kosplus_decompress(data, pos, out)
    return bytes(out)

# ---------------------------------------------------------------- mappings
def num(s):
    s = s.strip()
    neg = s.startswith('-'); s = s.lstrip('-')
    v = int(s[1:], 16) if s.startswith('$') else int(s)
    return -v if neg else v

def parse_maps(text):
    order = re.findall(r'mappingsTableEntry\.w\s+(\w+)', text)
    frames = {}; cur = None
    for line in text.splitlines():
        m = re.match(r'(\w+):\s*spriteHeader', line)
        if m: cur = m.group(1); frames[cur] = []; continue
        m = re.match(r'\s*spritePiece\s+(.*)', line)
        if m and cur:
            frames[cur].append([num(x) for x in m.group(1).split(',')])
    return [(name, frames[name]) for name in order]

def main():
    root, nem, maps = sys.argv[1:4]
    art = nem_decompress(open(nem, 'rb').read())
    frames = parse_maps(open(maps).read())

    map_lines = ["; ---------------------------------------------------------------------------",
                 "; Sprite mappings - Sonic on the title screen",
                 "; Tiles are numbered per frame: the DPLC loads each frame's tiles to",
                 "; ArtTile_Title_Sonic. Generated by 32X/tools/title_sonic_dplc.py.",
                 "; ---------------------------------------------------------------------------",
                 "Map_TSon_internal:\tmappingsTable"]
    dplc_lines = ["; ---------------------------------------------------------------------------",
                  "; Dynamic pattern load cues - Sonic on the title screen",
                  "; Generated by 32X/tools/title_sonic_dplc.py.",
                  "; ---------------------------------------------------------------------------",
                  "DPLC_TSon:\tmappingsTable"]
    for i, _ in enumerate(frames):
        map_lines.append("\tmappingsTableEntry.w\tMap_TSon_f%d" % i)
        dplc_lines.append("\tmappingsTableEntry.w\tDPLC_TSon_f%d" % i)
    map_lines.append(""); dplc_lines.append("")
    most = 0
    for i, (_, pieces) in enumerate(frames):
        runs = sorted((p[4], p[4] + p[2] * p[3]) for p in pieces)
        merged = []
        for a, b in runs:
            if merged and a <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        base = {}; vram = 0; entries = []
        for a, b in merged:
            base[(a, b)] = vram
            t = a
            while t < b:
                k = min(16, b - t); entries.append((k, t)); t += k
            vram += b - a
        most = max(most, vram)
        map_lines.append("Map_TSon_f%d:\tspriteHeader" % i)
        for p in pieces:
            a, b = next(r for r in merged if r[0] <= p[4] < r[1])
            tile = base[(a, b)] + p[4] - a
            q = list(p); q[4] = tile
            map_lines.append("\tspritePiece\t" + ", ".join(
                ("$%X" % v if v >= 10 else str(v)) if v >= 0 else "-$%X" % -v for v in q))
        map_lines += ["Map_TSon_f%d_End" % i, ""]
        dplc_lines.append("DPLC_TSon_f%d:\tdplcHeader" % i)
        dplc_lines += ["\tdplcEntry\t$%X, $%X" % e for e in entries]
        dplc_lines += ["DPLC_TSon_f%d_End" % i, ""]
    if most > 0x210:
        sys.exit("a frame needs %d tiles, more than fit before the TM art" % most)

    packed = kosplus_moduled(art)
    assert kosplus_moduled_decompress(packed) == art, "Kosinski+ round trip failed"
    os.makedirs(os.path.join(root, 'artkospm'), exist_ok=True)
    open(os.path.join(root, 'artkospm', 'Title Screen Sonic.kospm'), 'wb').write(packed)
    open(os.path.join(root, '_maps', 'Title Screen Sonic.asm'), 'w').write("\n".join(map_lines) + "\n")
    open(os.path.join(root, '_maps', 'Title Screen Sonic - DPLC.asm'), 'w').write("\n".join(dplc_lines) + "\n")
    print("art %d bytes (%d tiles) -> %d bytes Kosinski+; largest frame %d tiles"
          % (len(art), len(art) // 32, len(packed), most))

if __name__ == '__main__':
    main()
