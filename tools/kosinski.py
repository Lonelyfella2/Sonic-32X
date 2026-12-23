"""Kosinski compression, as read by KosDec in sonic.asm.

kos_decode(data) -> bytes
kos_encode(data) -> bytes   (greedy LZ; output decodes with KosDec)

The descriptor is 16 bits, little endian, read lowest bit first. A new
descriptor is read as soon as the last bit of the old one has been used,
before the data bytes that belong to that last bit.
"""


def kos_decode(src):
    pos = 0
    out = bytearray()

    class B:
        pass
    st = B()
    st.desc = src[0] | src[1] << 8
    st.left = 16
    pos = 2

    def bit():
        nonlocal pos
        b = st.desc & 1
        st.desc >>= 1
        st.left -= 1
        if st.left == 0:
            st.desc = src[pos] | src[pos + 1] << 8
            pos += 2
            st.left = 16
        return b

    while True:
        if bit():
            out.append(src[pos]); pos += 1
            continue
        if bit():
            lo, hi = src[pos], src[pos + 1]; pos += 2
            dist = 0x2000 - ((((hi & 0xF8) << 5) | lo) & 0x1FFF)
            n = hi & 7
            if n:
                n += 2
            else:
                c = src[pos]; pos += 1
                if c == 0:
                    break
                if c == 1:
                    continue
                n = c + 1
        else:
            n = (bit() << 1 | bit()) + 2
            dist = 0x100 - src[pos]; pos += 1
        for _ in range(n):
            out.append(out[-dist])
    return bytes(out)


def kos_encode(data):
    out = bytearray()
    bits = []
    pending = bytearray()

    def put_bit(b):
        nonlocal pending
        bits.append(b)
        if len(bits) == 16:
            d = sum(v << i for i, v in enumerate(bits))
            out.extend((d & 0xFF, d >> 8)); out.extend(pending)
            bits.clear(); pending = bytearray()

    def put_byte(v):
        pending.append(v)

    n = len(data)
    heads = {}
    i = 0
    while i < n:
        best_len, best_dist = 0, 0
        if i + 2 <= n:
            for j in reversed(heads.get(data[i:i + 2], [])[-512:]):
                d = i - j
                if d > 0x2000:
                    break
                m = 2
                lim = min(256, n - i)
                while m < lim and data[j + m] == data[i + m]:
                    m += 1
                if m > best_len:
                    best_len, best_dist = m, d
                    if m == lim:
                        break
        use = None
        if best_len >= 2 and best_len <= 5 and best_dist <= 256:
            use = 'inline'
        elif best_len >= 3:
            use = 'full'
        elif best_len == 2 and best_dist <= 256:
            use = 'inline'
        if use == 'full' and best_len <= 5 and best_dist <= 256:
            use = 'inline'
        if use is None:
            put_bit(1); put_byte(data[i]); step = 1
        elif use == 'inline':
            L = min(best_len, 5)
            put_bit(0); put_bit(0)
            put_bit((L - 2) >> 1); put_bit((L - 2) & 1)
            put_byte((0x100 - best_dist) & 0xFF); step = L
        else:
            L = best_len
            low13 = (0x2000 - best_dist) & 0x1FFF
            put_bit(0); put_bit(1)
            if L <= 9:
                put_byte(low13 & 0xFF); put_byte(((low13 >> 5) & 0xF8) | (L - 2))
            else:
                put_byte(low13 & 0xFF); put_byte((low13 >> 5) & 0xF8); put_byte(L - 1)
            step = L
        for k in range(i, min(i + step, n - 1)):
            heads.setdefault(data[k:k + 2], []).append(k)
        i += step
    # end marker
    put_bit(0); put_bit(1)
    put_byte(0x00); put_byte(0xF0); put_byte(0x00)
    d = sum(v << i for i, v in enumerate(bits))
    out.extend((d & 0xFF, d >> 8)); out.extend(pending)
    return bytes(out)


if __name__ == '__main__':
    import sys
    raw = kos_decode(open(sys.argv[1], 'rb').read())
    enc = kos_encode(raw)
    assert kos_decode(enc) == raw
    print(len(raw), 'bytes; original', len(open(sys.argv[1], 'rb').read()), 're-encoded', len(enc))
