import struct, os, glob, hashlib

def main():
    def sha(p):
        h = hashlib.sha256()
        with open(p, 'rb') as f:
            for c in iter(lambda: f.read(1 << 20), b''):
                h.update(c)
        return h.hexdigest()

    rep = open('datawin_report.txt', 'w', encoding='utf-8')
    def w(s=''):
        rep.write(s + '\n')
        try:
            rep.flush()
        except Exception:
            pass

    def valid_chunk_name(b):
        return len(b) == 4 and all((65 <= c <= 90) or (48 <= c <= 57) for c in b)

    path = 'assets/data.win'
    if not os.path.exists(path):
        hits = glob.glob('extracted/**/data.win', recursive=True)
        path = hits[0] if hits else None
    if not path:
        w('data.win nao encontrado')
        rep.close()
        return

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
        if ptr is None or ptr < 0 or ptr + 4 > len(data):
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

    for n, o, s in chunks:
        if n == 'STRG' and s >= 8:
            base = o + 8
            cnt = struct.unpack('<I', data[base:base + 4])[0]
            w('')
            w('STRG: %d strings' % cnt)
            lines = []
            for i in range(cnt):
                try:
                    ptr = struct.unpack('<I', data[base + 4 + 4 * i:base + 8 + 4 * i])[0]
                    st = read_str(ptr)
                    lines.append('%d\t%s' % (ptr, st if st else '<ilegivel>'))
                except Exception:
                    lines.append('0\t<ilegivel>')
            with open('datawin_strings.txt', 'w', encoding='utf-8') as f:
                f.write('\n'.join(lines))
            w('strings completas gravadas em datawin_strings.txt')
            break

    w('')
    for n, o, s in chunks:
        if n in ('SPRT', 'OBJT', 'ROOM', 'SOND', 'BGND', 'SCPT', 'FONT', 'TMLN') and s >= 8:
            base = o + 8
            cnt = struct.unpack('<I', data[base:base + 4])[0]
            w('%s: %d entradas' % (n, cnt))
            names = []
            for i in range(min(cnt, 2000)):
                try:
                    ep = struct.unpack('<I', data[base + 4 + 4 * i:base + 8 + 4 * i])[0]
                except Exception:
                    names.append('?'); continue
                found = None
                for cand in range(0, 64, 4):
                    if ep + cand + 4 <= len(data):
                        v = struct.unpack('<I', data[ep + cand:ep + cand + 4])[0]
                        st = read_str(v)
                        if st:
                            found = st
                            break
                names.append(found if found else '?')
            fname = 'nomes_%s.txt' % n.lower()
            with open(fname, 'w', encoding='utf-8') as f:
                f.write('\n'.join(names))
            w('  gravado em %s; primeiros 80: %s' % (fname, names[:80]))
            if cnt:
                try:
                    ep0 = struct.unpack('<I', data[base + 4:base + 8])[0]
                    dws = []
                    for k in range(10):
                        if ep0 + 8 + 4 * k <= len(data):
                            dws.append(hex(struct.unpack('<I', data[ep0 + 4 * k:ep0 + 4 + 4 * k])[0]))
                    w('  primeira entrada ep=0x%x dwords=%s' % (ep0, dws))
                except Exception as e:
                    w('  primeira entrada: erro %s' % e)
            w('')

    for n, o, s in chunks:
        if n in ('CODE', 'TPAG', 'TXTR', 'AUDO', 'VARI', 'FUNC') and s >= 4:
            cnt = struct.unpack('<I', data[o + 8:o + 12])[0]
            w('%s: primeiroDWORD=%d' % (n, cnt))

    w('')
    w('=== FIM ===')
    rep.close()


import traceback
try:
    main()
except Exception:
    import traceback as tb
    with open("erros_datawin.txt", "w", encoding="utf-8") as f:
        tb.print_exc(file=f)
    print("ERRO capturado em erros_datawin.txt")
