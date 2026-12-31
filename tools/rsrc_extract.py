import struct, os, hashlib

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

rep = open('rsrc_report.txt', 'w', encoding='utf-8')
def w(s=''):
    rep.write(s + '\n'); print(s, flush=True)

MAGICS = [
    (b'PK\x03\x04', 'zip'),
    (b'Rar!\x1a\x07', 'rar'),
    (b'7z\xbc\xaf\x27\x1c', '7z'),
    (b'MZ', 'pe'),
    (b'\x89PNG', 'png'),
    (b'OggS', 'ogg'),
    (b'RIFF', 'riff/wav'),
    (b'FORM', 'form(gm?)'),
    (b'\x1f\x8b', 'gzip'),
    (b'BZh', 'bzip2'),
]

def detect(b):
    for m, name in MAGICS:
        if b.startswith(m):
            if name == 'form(gm?)' and len(b) >= 12:
                nxt = b[8:12]
                if not all((65 <= c <= 90) or (48 <= c <= 57) for c in nxt):
                    continue
            return name
    return None

path = 'assets/SONIC.EXE'
data = open(path, 'rb').read()
w('arquivo: %s  tamanho=%d' % (path, len(data)))
w('sha256: %s' % sha(path))

pe_off = struct.unpack('<I', data[0x3c:0x40])[0]
nsec = struct.unpack('<H', data[pe_off + 6:pe_off + 8])[0]
opt_size = struct.unpack('<H', data[pe_off + 20:pe_off + 22])[0]
sec_off = pe_off + 24 + opt_size
sections = []
for i in range(nsec):
    s = data[sec_off + 40 * i: sec_off + 40 * i + 40]
    name = s[:8].rstrip(b'\x00').decode('latin-1', 'replace')
    vsize, va, rsize, ra = struct.unpack('<IIII', s[8:24])
    sections.append((name, va, vsize, ra, rsize))
    w('seccao %-8s va=0x%x vsize=0x%x raw=0x%x rawsize=0x%x' % (name, va, vsize, ra, rsize))

def rva_to_off(rva):
    for name, va, vsize, ra, rsize in sections:
        if va <= rva < va + max(vsize, rsize):
            return ra + (rva - va)
    return None

os.makedirs('carved', exist_ok=True)

# varre a arvore de recursos .rsrc
rsrc = [s for s in sections if s[0] == '.rsrc']
if rsrc:
    name, va, vsize, ra, rsize = rsrc[0]
    w('')
    w('.rsrc em raw 0x%x tamanho 0x%x' % (ra, rsize))
    base = ra

    def read_dir(off, depth, path_label):
        if off + 16 > len(data):
            return
        named, ided = struct.unpack('<HH', data[off + 12:off + 16])
        for i in range(named + ided):
            eoff = off + 16 + 8 * i
            name_id, offset = struct.unpack('<II', data[eoff:eoff + 8])
            if name_id & 0x80000000:
                noff = base + (name_id & 0x7fffffff)
                try:
                    ln = struct.unpack('<H', data[noff:noff + 2])[0]
                    label = data[noff + 2:noff + 2 + ln * 2].decode('utf-16le', 'replace')
                except Exception:
                    label = 'nome_ilegivel'
            else:
                label = str(name_id)
            cur = path_label + '/' + label
            if offset & 0x80000000:
                read_dir(base + (offset & 0x7fffffff), depth + 1, cur)
            else:
                doff = base + offset
                try:
                    dva, dsize = struct.unpack('<II', data[doff:doff + 8])
                    foff = rva_to_off(dva)
                    if foff is None:
                        w('RECURSO %s: rva 0%x nao mapeado' % (cur, dva))
                        continue
                    blob = data[foff:foff + dsize]
                    kind = detect(blob[:16]) or 'desconhecido'
                    w('RECURSO %-40s tamanho=%d tipo=%s fileoff=0x%x' % (cur, dsize, kind, foff))
                    if kind in ('zip', 'rar', '7z', 'pe', 'gzip', 'bzip2') or (kind == 'form(gm?)'):
                        safe = cur.replace('/', '_').strip('_') + '.' + kind.split('(')[0]
                        outp = os.path.join('carved', safe)
                        with open(outp, 'wb') as f:
                            f.write(blob)
                        w('  -> gravado em %s (sha256=%s)' % (outp, sha(outp)))
                except Exception as e:
                    w('RECURSO %s: erro %s' % (cur, e))

    read_dir(base, 0, '')
else:
    w('.rsrc nao encontrada')

# varredura global de assinaturas
w('')
w('--- varredura global de assinaturas no arquivo inteiro ---')
found = {}
for m, name in MAGICS:
    start = 0
    count = 0
    offs = []
    while True:
        idx = data.find(m, start)
        if idx < 0:
            break
        count += 1
        if len(offs) < 40:
            nxt = data[idx + 8:idx + 12]
            ok = True
            if name == 'form(gm?)' and not all((65 <= c <= 90) or (48 <= c <= 57) for c in nxt):
                ok = False
            if ok:
                offs.append(idx)
        start = idx + 1
    if count:
        found[name] = (count, offs)
        w('%-10s %d ocorrencia(s); primeiras: %s' % (name, count, [hex(o) for o in offs[:40]]))

w('')
w('=== FIM ===')
rep.close()
