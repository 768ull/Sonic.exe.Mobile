import struct, os, glob, hashlib

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

rep = open('datawin_report.txt', 'w', encoding='utf-8')
def w(s=''):
    rep.write(s + '\n')

def valid_chunk_name(b):
    return len(b) == 4 and all((65 <= c <= 90) or (48 <= c <= 57) for c in b)

path = 'assets/data.win'
if not os.path.exists(path):
    hits = glob.glob('extracted/**/data.win', recursive=True)
    path = hits[0] if hits else None

if not path:
    w('data.win nao encontrado')
else:
    data = open(path, 'rb').read()
    w('arquivo: %s tamanho=%d sha256=%s' % (path, len(data), sha(path)))
    total = struct.unpack('<I', data[4:8])[0]
    w('FORM: %d bytes' % total)
    off = 8
    chunks = []
    while off + 8 <= len(data):
        name = data[off:off + 4]
        if not valid_chunk_name(name):
            w('chunk invalido em 0x%x: %r' % (off, name))
            break
        size = struct.unpack('<I', data[off + 4:off + 8])[0]
        chunks.append((name.decode('latin-1'), off, size))
        off += 8 + size

    w('')
    w('chunks (%d):' % len(chunks))
    for n, o, s in chunks:
        w('  %-5s offset=0x%08x tamanho=%d' % (n, o, s))

    def read_str(ptr):
        if ptr is None or ptr + 4 > len(data) or ptr < 0:
            return None
        slen = struct.unpack('<I', data[ptr:ptr + 4])[0]
        if slen == 0 or slen > 4096 or ptr + 4 + slen > len(data):
            return None
        s = data[ptr + 4:ptr + 4 + slen]
        try:
            t = s.decode('utf-8')
        except Exception:
            return None
        if all((32 <= ord(ch) < 127) or ch in '\n\r\t' for ch in t):
            return t
        return None

    # mapa de ponteiros STRG
    strmap = {}
    for n, o, s in chunks:
        if n == 'STRG' and s >= 8:
            base = o + 8
            cnt = struct.unpack('<I', data[base:base + 4])[0]
            w('')
            w('STRG: %d strings' % cnt)
            allstr = []
            for i in range(cnt):
                try:
                    ptr = struct.unpack('<I', data[base + 4 + 4 * i:base + 8 + 4 * i])[0]
                    st = read_str(ptr)
                    strmap[ptr] = st or '<ilegivel>'
                    allstr.append((ptr, st))
                except Exception:
                    allstr.append((0, None))
            with open('datawin_strings.txt', 'w', encoding='utf-8') as f:
                f.write('\n'.join((str(p) + '\t' + (t if t else '<ilegivel>')) for p, t in allstr))
            w('todas as strings gravadas em datawin_strings.txt (formato: offset\ttexto)')
            break

    w('')
    for n, o, s in chunks:
        if n in ('SPRT', 'OBJT', 'ROOM', 'SOND', 'BGND', 'SCPT', 'FONT') and s >= 8:
            base = o + 8
            cnt = struct.unpack('<I', data[base:base + 4])[0]
            w('%s: %d entradas (diagnostico de ponteiros)' % (n, cnt))
            names = []
            for i in range(min(cnt, 500)):
                try:
                    ep = struct.unpack('<I', data[base + 4 + 4 * i:base + 8 + 4 * i])[0]
                except Exception:
                    names.append('?'); continue
                found = None
                for cand in range(0, 40, 4):
                    if ep + cand + 4 <= len(data):
                        v = struct.unpack('<I', data[ep + cand:ep + cand + 4])[0]
                        st = read_str(v)
                        if st:
                            found = st
                            break
                if found is None and ep in strmap:
                    found = strmap[ep]
                names.append(found if found else '?')
            fname = 'nomes_%s.txt' % n.lower()
            with open(fname, 'w', encoding='utf-8') as f:
                f.write('\n'.join(names))
            w('  nomes gravados em %s; primeiros 60: %s' % (fname, names[:60]))
            if cnt:
                ep0 = struct.unpack('<I', data[base + 4:base + 8])[0]
                dws = [struct.unpack('<I', data[ep0 + 4 * k:ep0 + 8 + 4 * k])[0] for k in range(8) if ep0 + 8 + 4 * k <= len(data)]
                w('  primeira entrada: ep=0x%x dwords=%s' % (ep0, [hex(d) for d in dws]))
            w('')

    for n, o, s in chunks:
        if n == 'VARI' and s >= 8:
            base = o + 8
            cnt = struct.unpack('<I', data[base:base + 4])[0]
            w('VARI: primeiroDWORD=%d tamanho=%d' % (cnt, s))
            names = []
            for i in range(min(cnt, 2000)):
                try:
                    ep = struct.unpack('<I', data[base + 4 + 4 * i:base + 8 + 4 * i])[0]
                    st = None
                    for cand in range(0, 24, 4):
                        if ep + cand + 4 <= len(data):
                            v = struct.unpack('<I', data[ep + cand:ep + cand + 4])[0]
                            st = read_str(v)
                            if st:
                                break
                    names.append(st if st else '?')
                except Exception:
                    names.append('?')
            fname = 'nomes_vari.txt'
            with open(fname, 'w', encoding='utf-8') as f:
                f.write('\n'.join(names))
            w('  gravado em %s; primeiros 80: %s' % (fname, names[:80]))
            w('')

    for n, o, s in chunks:
        if n == 'CODE' and s >= 4:
            cnt = struct.unpack('<I', data[o + 8:o + 12])[0]
            w('CODE: primeiroDWORD=%d (provavel numero de entradas de bytecode)' % cnt)
        if n == 'TPAG' and s >= 4:
            cnt = struct.unpack('<I', data[o + 8:o + 12])[0]
            w('TPAG: primeiroDWORD=%d' % cnt)
        if n == 'TXTR' and s >= 4:
            cnt = struct.unpack('<I', data[o + 8:o + 12])[0]
            w('TXTR: primeiroDWORD=%d texturas' % cnt)
        if n == 'AUDO' and s >= 4:
            cnt = struct.unpack('<I', data[o + 8:o + 12])[0]
            w('AUDO: primeiroDWORD=%d audios' % cnt)

w('')
w('=== FIM ===')
rep.close()
print('datawin_report.txt ok')
