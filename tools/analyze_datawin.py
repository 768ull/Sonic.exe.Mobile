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
    w('data.win nao encontrado em assets/ nem em extracted/')
else:
    data = open(path, 'rb').read()
    w('arquivo: %s' % path)
    w('tamanho: %d' % len(data))
    w('sha256: %s' % sha(path))
    if data[:4] != b'FORM':
        w('cabecalho FORM nao encontrado; nao parece um data.win do GameMaker')
    else:
        total = struct.unpack('<I', data[4:8])[0]
        w('FORM: %d bytes' % total)
        off = 8
        chunks = []
        while off + 8 <= len(data):
            name = data[off:off + 4]
            if not valid_chunk_name(name):
                w('chunk invalido em 0x%x: %r; encerrando varredura' % (off, name))
                break
            size = struct.unpack('<I', data[off + 4:off + 8])[0]
            chunks.append((name.decode('latin-1'), off, size))
            off += 8 + size
        w('')
        w('chunks encontrados (%d):' % len(chunks))
        for n, o, s in chunks:
            w('  %-5s offset=0x%08x tamanho=%d' % (n, o, s))

        def read_str(ptr):
            if ptr + 4 > len(data):
                return None
            slen = struct.unpack('<I', data[ptr:ptr + 4])[0]
            if ptr + 4 + slen > len(data):
                return None
            return data[ptr + 4:ptr + 4 + slen].decode('utf-8', 'replace')

        w('')
        for n, o, s in chunks:
            if n in ('SPRT', 'OBJT', 'ROOM', 'SOND', 'BGND', 'PATH', 'FONT', 'SCPT', 'SEQN', 'EXTN') and s >= 8:
                base = o + 8
                cnt = struct.unpack('<I', data[base:base + 4])[0]
                if cnt > 200000:
                    w('%s: contagem suspeita (%d); pulado' % (n, cnt))
                    continue
                names = []
                for i in range(cnt):
                    try:
                        ep = struct.unpack('<I', data[base + 4 + 4 * i:base + 8 + 4 * i])[0]
                        nptr = struct.unpack('<I', data[ep:ep + 4])[0]
                        names.append(read_str(nptr) or '?')
                    except Exception:
                        names.append('?')
                fname = 'nomes_%s.txt' % n.lower()
                with open(fname, 'w', encoding='utf-8') as f:
                    f.write('\n'.join(names))
                w('%s: %d entradas; nomes gravados em %s' % (n, cnt, fname))
                w('  primeiros 120 nomes: %s' % names[:120])

        # GEN8: metadados basicos
        for n, o, s in chunks:
            if n == 'GEN8':
                b = data[o + 8:o + 8 + min(s, 200)]
                w('')
                w('GEN8 (primeiros 200 bytes, hex): %s' % b[:60].hex())
                try:
                    # possivel ponteiro para nome do jogo no inicio
                    for cand in range(8, 40, 4):
                        ptr = struct.unpack('<I', data[o + 8 + cand:o + 12 + cand])[0]
                        st = read_str(ptr)
                        if st and 2 <= len(st) <= 60 and all(32 <= ord(ch) < 127 for ch in st):
                            w('GEN8 possivel nome do jogo (offset %d): %r' % (cand, st))
                except Exception:
                    pass

        for n, o, s in chunks:
            if n == 'STRG' and s >= 8:
                base = o + 8
                cnt = struct.unpack('<I', data[base:base + 4])[0]
                w('')
                w('STRG: %d strings' % cnt)
                strs = []
                for i in range(cnt):
                    try:
                        ptr = struct.unpack('<I', data[base + 4 + 4 * i:base + 8 + 4 * i])[0]
                        strs.append(read_str(ptr) or '<ilegivel>')
                    except Exception:
                        strs.append('<ilegivel>')
                with open('datawin_strings.txt', 'w', encoding='utf-8') as f:
                    f.write('\n'.join(strs))
                w('primeiras 150 strings:')
                for t in strs[:150]:
                    w('  %r' % t)
                break

w('')
w('=== FIM ===')
rep.close()
print('datawin_report.txt ok')
