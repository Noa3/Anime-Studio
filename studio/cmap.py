"""Minimal TrueType cmap reader (formats 4 and 12), no dependencies."""
import struct, sys, json
def cmap(path):
    d = open(path, 'rb').read()
    n = struct.unpack('>H', d[4:6])[0]
    tabs = {d[12+16*i:16+16*i].decode(): struct.unpack('>II', d[20+16*i:28+16*i]) for i in range(n)}
    off = tabs['cmap'][0]
    nt = struct.unpack('>H', d[off+2:off+4])[0]
    chars = set()
    for i in range(nt):
        pid, eid, so = struct.unpack('>HHI', d[off+4+8*i:off+12+8*i])
        s = off + so
        fmt = struct.unpack('>H', d[s:s+2])[0]
        if fmt == 4:
            sc = struct.unpack('>H', d[s+6:s+8])[0] // 2
            ends = struct.unpack('>%dH' % sc, d[s+14:s+14+2*sc])
            starts = struct.unpack('>%dH' % sc, d[s+16+2*sc:s+16+4*sc])
            for a, b in zip(starts, ends):
                chars.update(range(a, b+1))
        elif fmt == 12:
            ng = struct.unpack('>I', d[s+12:s+16])[0]
            for g in range(ng):
                a, b, _ = struct.unpack('>III', d[s+16+12*g:s+28+12*g])
                chars.update(range(a, b+1))
    return chars
if __name__ == '__main__':
    f, txt = sys.argv[1], sys.argv[2]
    c = cmap(f)
    print([ch for ch in txt if ord(ch) not in c] or 'ok')
