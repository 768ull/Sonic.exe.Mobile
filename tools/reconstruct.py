import os, re, glob, hashlib

def main():
    def sha(p):
        h = hashlib.sha256()
        with open(p, 'rb') as f:
            for c in iter(lambda: f.read(1 << 20), b''):
                h.update(c)
        return h.hexdigest()

    rep = open('reconstruction_report.txt', 'w', encoding='utf-8')
    def w(s=''):
        rep.write(s + '\n'); print(s, flush=True)

    w('=== RECONSTRUCAO DO EXECUTAVEL ===')
    ref = 'assets/SONIC.EXE'
    ref_hash = sha(ref) if os.path.exists(ref) else None
    w('SONIC.EXE de referencia (release): %s' % ref_hash)

    bats = sorted(set(glob.glob('extracted/**/*.bat', recursive=True) + glob.glob('assets/*.bat')))
    w('.bat encontrados: %s' % bats)

    def find_by_name(name):
        hits = glob.glob('**/' + os.path.basename(name), recursive=True)
        return hits[0] if hits else None

    candidates = []
    for bat in bats:
        try:
            text = open(bat, 'rb').read().decode('latin-1')
        except Exception as e:
            w('nao consegui ler %s: %s' % (bat, e)); continue
        w('')
        w('--- conteudo de %s ---' % bat)
        w(text)
        base = os.path.dirname(bat)
        for m in re.finditer(r'(?im)^\s*copy\s+/b\s+(.+?)\s*$', text):
            line = m.group(1)
            w('linha copy /b detectada: %s' % line)
            parts = [p.strip().strip('"') for p in line.split('+') if p.strip()]
            if not parts:
                continue
            tail = parts[-1].split()
            srcs = parts[:-1] + tail[1:]
            resolved = []
            ok = True
            for s in srcs:
                s = s.strip().strip('"')
                p1 = os.path.join(base, s)
                if os.path.exists(p1):
                    resolved.append(p1)
                else:
                    alt = find_by_name(s)
                    if alt:
                        resolved.append(alt)
                    else:
                        w('  segmento nao encontrado: %s' % s)
                        ok = False
            if ok and resolved:
                candidates.append(('%s (ordem do .bat)' % bat, resolved))

    all_files = [p for p in glob.glob('extracted/**/*', recursive=True) if os.path.isfile(p)]
    seg_files = [p for p in all_files
                 if not p.lower().endswith(('.bat', '.zip', '.exe', '.txt', '.sha256', '.md5', '.dll'))
                 and re.search(r'(?i)part0*\d+', os.path.basename(p))]
    if len(seg_files) > 1 and ref_hash:
        def natkey(p):
            nums = re.findall(r'(\d+)', os.path.basename(p))
            return [int(x) for x in nums] if nums else [0]
        ordered = sorted(seg_files, key=natkey)
        candidates.append(('ordem numerica pelo nome (fallback)', ordered))

    w('')
    w('candidatos de reconstrucao: %d' % len(candidates))
    match = False
    for label, paths in candidates:
        try:
            with open('SONIC_RECONSTRUIDO.exe', 'wb') as o:
                for p in paths:
                    with open(p, 'rb') as i:
                        while True:
                            c = i.read(1 << 20)
                            if not c:
                                break
                            o.write(c)
        except Exception as e:
            w('[FALHA] %s: %s' % (label, e)); continue
        h = sha('SONIC_RECONSTRUIDO.exe')
        size = os.path.getsize('SONIC_RECONSTRUIDO.exe')
        ok = (ref_hash is not None and h == ref_hash)
        w('[%s] %s | tamanho=%d sha256=%s' % ('MATCH EXATO' if ok else 'diferente  ', label, size, h))
        if ok:
            match = True
    w('')
    w('resultado final: %s' % ('RECONSTRUCAO VALIDADA POR SHA-256' if match else 'sem correspondencia exata ainda'))
    w('=== FIM ===')
    rep.close()


import traceback
try:
    main()
except Exception:
    import traceback as tb
    with open("erros_reconstruct.txt", "w", encoding="utf-8") as f:
        tb.print_exc(file=f)
    print("ERRO capturado em erros_reconstruct.txt")
