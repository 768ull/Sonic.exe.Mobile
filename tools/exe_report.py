import struct, hashlib, os

def main():
    def sha(p):
        h = hashlib.sha256()
        with open(p, 'rb') as f:
            for c in iter(lambda: f.read(1 << 20), b''):
                h.update(c)
        return h.hexdigest()

    out = open('exe_report.txt', 'w', encoding='utf-8')
    def w(s=''):
        out.write(s + '\n')

    w('=== RELATORIO DE EXECUTAVEIS ===')
    for path in ['assets/SONIC.EXE', 'assets/Sonic7.exe', 'SONIC_RECONSTRUIDO.exe']:
        if not os.path.exists(path):
            w('')
            w('[%s] ausente' % path)
            continue
        data = open(path, 'rb').read()
        w('')
        w('[%s]' % path)
        w('tamanho: %d bytes' % len(data))
        w('sha256: %s' % sha(path))
        w('assinatura MZ: %s' % (data[:2] == b'MZ'))
        if data[:2] == b'MZ' and len(data) > 0x400:
            try:
                pe_off = struct.unpack('<I', data[0x3c:0x40])[0]
                if data[pe_off:pe_off + 4] == b'PE\x00\x00':
                    nsec = struct.unpack('<H', data[pe_off + 6:pe_off + 8])[0]
                    opt_size = struct.unpack('<H', data[pe_off + 20:pe_off + 22])[0]
                    w('seccoes: %d' % nsec)
                    sec_off = pe_off + 24 + opt_size
                    for i in range(nsec):
                        s = data[sec_off + 40 * i: sec_off + 40 * i + 40]
                        name = s[:8].rstrip(b'\x00').decode('latin-1', 'replace')
                        vsize, va, rsize, ra = struct.unpack('<IIII', s[8:24])
                        w('  %-10s vsize=0x%x rawsize=0x%x' % (name, vsize, rsize))
            except Exception as e:
                w('erro ao ler PE: %s' % e)
        for marker in [b'GameMaker', b'YoYo', b'data.win', b'Delphi', b'Borland']:
            n = data.count(marker)
            if n:
                w('marcador %r: %d ocorrencia(s)' % (marker.decode('latin-1'), n))
    out.close()
    print('exe_report.txt ok')


import traceback
try:
    main()
except Exception:
    import traceback as tb
    with open("erros_exe.txt", "w", encoding="utf-8") as f:
        tb.print_exc(file=f)
    print("ERRO capturado em erros_exe.txt")
