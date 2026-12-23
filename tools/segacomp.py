"""Nemesis and Enigma (Sega) codecs, written for this port."""

class BitReader:
    def __init__(self, data, pos=0):
        self.d = data; self.pos = pos; self.bit = 0
    def read(self, n):
        v = 0
        for _ in range(n):
            byte = self.d[self.pos]
            v = (v << 1) | ((byte >> (7 - self.bit)) & 1)
            self.bit += 1
            if self.bit == 8:
                self.bit = 0; self.pos += 1
        return v

class BitWriter:
    def __init__(self):
        self.out = bytearray(); self.acc = 0; self.n = 0
    def write(self, v, n):
        for i in range(n - 1, -1, -1):
            self.acc = (self.acc << 1) | ((v >> i) & 1); self.n += 1
            if self.n == 8:
                self.out.append(self.acc); self.acc = 0; self.n = 0
    def flush(self):
        if self.n:
            self.out.append(self.acc << (8 - self.n)); self.acc = 0; self.n = 0
        return bytes(self.out)

# ---------------- Nemesis ----------------
def nem_decode(data):
    hdr = data[0] << 8 | data[1]
    xor = hdr >> 15; tiles = hdr & 0x7FFF
    pos = 2; table = {}; val = 0
    b = data[pos]; pos += 1
    while b != 0xFF:
        if b & 0x80:
            val = b & 0xF
            b = data[pos]; pos += 1
            continue
        run = ((b >> 4) & 7) + 1; ln = b & 0xF
        code = data[pos]; pos += 1
        table[(ln, code)] = (val, run)
        b = data[pos]; pos += 1
    br = BitReader(data, pos)
    nib = []; total = tiles * 64
    while len(nib) < total:
        code = 0; ln = 0
        while True:
            code = (code << 1) | br.read(1); ln += 1
            if ln == 6 and code == 0x3F:
                run = br.read(3) + 1; v = br.read(4); break
            if (ln, code) in table:
                v, run = table[(ln, code)]; break
            if ln > 8:
                raise ValueError("bad nemesis code")
        nib += [v] * run
    nib = nib[:total]
    out = bytearray()
    prev = 0
    for r in range(tiles * 8):
        row = 0
        for k in range(8): row = (row << 4) | nib[r * 8 + k]
        if xor:
            row ^= prev; prev = row
        out += row.to_bytes(4, 'big')
    return bytes(out)

def _nem_runs(nibs):
    runs = []; i = 0
    while i < len(nibs):
        v = nibs[i]; j = i
        while j < len(nibs) and nibs[j] == v and j - i < 8: j += 1
        runs.append((v, j - i)); i = j
    return runs

def _nem_encode_mode(art, xor):
    rows = [int.from_bytes(art[i:i + 4], 'big') for i in range(0, len(art), 4)]
    if xor:
        rows = [rows[0]] + [rows[i] ^ rows[i - 1] for i in range(1, len(rows))]
    nibs = []
    for r in rows: nibs += [(r >> (28 - 4 * k)) & 15 for k in range(8)]
    runs = _nem_runs(nibs)
    freq = {}
    for s in runs: freq[s] = freq.get(s, 0) + 1
    best = None
    syms_all = sorted(freq, key=lambda s: -freq[s])
    for keep in range(min(len(syms_all), 64), 0, -1):
        syms = syms_all[:keep]
        esc = sum(freq[s] for s in syms_all[keep:])
        lengths = _huff_lengths([freq[s] for s in syms] + [max(esc, 1)])
        lengths = lengths[:-1]   # the escape just reserves space
        lengths = [min(max(l, 1), 8) for l in lengths]
        # make room: total Kraft sum must leave the 111111 prefix (1/64) free
        def kraft(): return sum(2 ** (8 - l) for l in lengths)
        order = sorted(range(keep), key=lambda i: freq[syms[i]])
        while kraft() > 256 - 4:
            for i in order:
                if lengths[i] < 8:
                    lengths[i] += 1; break
            else:
                break
        if kraft() > 252: continue
        bits = sum(freq[s] * l for s, l in zip(syms, lengths)) + esc * 13
        if best is None or bits < best[0]:
            best = (bits, syms, lengths)
        if keep < len(syms_all) - 40: break
    bits, syms, lengths = best
    # canonical codes, shortest first: the unused space ends up at the top (111111...)
    idx = sorted(range(len(syms)), key=lambda i: (lengths[i], syms[i]))
    codes = {}; code = 0; prevlen = lengths[idx[0]]
    for i in idx:
        code <<= (lengths[i] - prevlen); prevlen = lengths[i]
        codes[syms[i]] = (code, lengths[i]); code += 1
    for s, (c, l) in codes.items():
        assert not (l >= 6 and (c >> (l - 6)) == 0x3F)
    out = bytearray(((xor << 15) | (len(art) // 32)).to_bytes(2, 'big'))
    for v in range(16):
        ent = [(s, codes[s]) for s in codes if s[0] == v]
        if not ent: continue
        out.append(0x80 | v)
        for (vv, run), (c, l) in sorted(ent):
            out.append(((run - 1) << 4) | l); out.append(c)
    out.append(0xFF)
    bw = BitWriter()
    for s in runs:
        if s in codes:
            c, l = codes[s]; bw.write(c, l)
        else:
            bw.write(0x3F, 6); bw.write(s[1] - 1, 3); bw.write(s[0], 4)
    return bytes(out) + bw.flush()

def _huff_lengths(w):
    import heapq
    if len(w) == 1: return [1]
    h = [(x, i, [i]) for i, x in enumerate(w)]
    heapq.heapify(h); L = [0] * len(w); c = len(w)
    while len(h) > 1:
        a = heapq.heappop(h); b = heapq.heappop(h)
        for i in a[2] + b[2]: L[i] += 1
        heapq.heappush(h, (a[0] + b[0], c, a[2] + b[2])); c += 1
    return L

def nem_encode(art):
    a = _nem_encode_mode(art, 0); b = _nem_encode_mode(art, 1)
    return a if len(a) <= len(b) else b

# ---------------- Enigma ----------------
def eni_decode(data, base=0):
    n = data[0]; mask = data[1]
    inc = data[2] << 8 | data[3]; lit = data[4] << 8 | data[5]
    br = BitReader(data, 6); out = []
    def inline():
        v = 0
        for bit, sh in ((0x10, 15), (0x08, 14), (0x04, 13), (0x02, 12), (0x01, 11)):
            if mask & bit and br.read(1): v |= 1 << sh
        return (v | br.read(n)) + base & 0xFFFF
    while True:
        if br.read(1) == 0:
            t = br.read(1); cnt = br.read(4) + 1
            for _ in range(cnt):
                if t == 0: out.append((inc + base) & 0xFFFF); inc += 1
                else: out.append((lit + base) & 0xFFFF)
        else:
            t = br.read(2); cnt = br.read(4)
            if t == 3:
                if cnt == 15: break
                for _ in range(cnt + 1): out.append(inline())
            else:
                v = inline()
                for _ in range(cnt + 1):
                    out.append(v)
                    if t == 1: v = (v + 1) & 0xFFFF
                    elif t == 2: v = (v - 1) & 0xFFFF
    return out

def eni_encode(words):
    from collections import Counter
    flags = 0
    for w in words: flags |= w
    mask = ((flags >> 15) & 1) << 4 | ((flags >> 14) & 1) << 3 | ((flags >> 13) & 1) << 2 | ((flags >> 12) & 1) << 1 | ((flags >> 11) & 1)
    n = max(1, max((w & 0x7FF).bit_length() for w in words))
    lit = Counter(words).most_common(1)[0][0]
    inc0 = inc = min(w for w in words)  # start of the incrementing copy
    bw = BitWriter(); i = 0; L = len(words); pending = []
    def put_inline(v):
        for bit, sh in ((0x10, 15), (0x08, 14), (0x04, 13), (0x02, 12), (0x01, 11)):
            if mask & bit: bw.write((v >> sh) & 1, 1)
        bw.write(v & 0x7FF, n)
    def flush_pending():
        while pending:
            chunk = pending[:15]; del pending[:15]
            bw.write(0b111, 3); bw.write(len(chunk) - 1, 4)
            for v in chunk: put_inline(v)
    while i < L:
        w = words[i]
        # candidates: (length, kind)
        def runlen(f):
            k = 0
            while i + k < L and k < 16 and f(k): k += 1
            return k
        c_inc = runlen(lambda k: words[i + k] == inc + k)
        c_lit = runlen(lambda k: words[i + k] == lit)
        c_same = runlen(lambda k: words[i + k] == w)
        c_up = runlen(lambda k: words[i + k] == (w + k) & 0xFFFF)
        c_dn = runlen(lambda k: words[i + k] == (w - k) & 0xFFFF)
        best = max(c_inc, c_lit)
        if best >= 1 and best >= max(c_same, c_up, c_dn) - 1:
            flush_pending()
            if c_inc >= c_lit:
                bw.write(0b00, 2); bw.write(c_inc - 1, 4); inc += c_inc; i += c_inc
            else:
                bw.write(0b01, 2); bw.write(c_lit - 1, 4); i += c_lit
            continue
        m = max(c_same, c_up, c_dn)
        if m >= 2:
            flush_pending()
            t = 0b100 if c_same == m else (0b101 if c_up == m else 0b110)
            bw.write(t, 3); bw.write(m - 1, 4); put_inline(w); i += m
            continue
        pending.append(w); i += 1
    flush_pending()
    bw.write(0b111, 3); bw.write(15, 4)
    hdr = bytes([n, mask]) + inc0.to_bytes(2, 'big') + lit.to_bytes(2, 'big')
    return hdr + bw.flush()
