import glob
import hashlib
import os
import re
import sys


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def natural_key(path):
    return [int(part) for part in re.findall(r"\d+", os.path.basename(path))]


def main():
    report_path = "reconstruction_report.txt"
    lines = []

    def log(message=""):
        lines.append(str(message))
        print(message, flush=True)

    reference = "assets/SONIC.EXE"
    expected_hash = sha256(reference) if os.path.isfile(reference) else None
    log("=== RECONSTRUCAO DO SONIC.EXE ===")
    log(f"Referencia: {reference if expected_hash else 'ausente'}")
    log(f"SHA-256 esperado: {expected_hash or 'NAO DISPONIVEL'}")

    part_paths = sorted(
        glob.glob("extracted/**/SONIC.EXE.part*", recursive=True),
        key=natural_key,
    )
    part_names = [os.path.basename(path) for path in part_paths]
    expected_names = [f"SONIC.EXE.part{i:03d}" for i in range(1, 8)]
    log(f"Segmentos encontrados: {len(part_paths)}")
    for path in part_paths:
        log(f"  {os.path.getsize(path):>10} bytes  {path}")

    if part_names != expected_names:
        log(f"[ERRO] Sequencia esperada: {expected_names}")
        log(f"[ERRO] Sequencia recebida: {part_names}")
        with open(report_path, "w", encoding="utf-8") as stream:
            stream.write("\n".join(lines) + "\n")
        return 1

    by_basename = {}
    for path in part_paths:
        by_basename.setdefault(os.path.basename(path), []).append(path)

    bat_files = sorted(set(
        glob.glob("extracted/**/*.bat", recursive=True)
        + glob.glob("assets/*.bat")
    ))
    log(f"Scripts .bat encontrados: {bat_files or 'nenhum'}")

    candidates = []
    for bat_path in bat_files:
        try:
            bat_text = open(bat_path, "rb").read().decode("latin-1")
        except OSError as exc:
            log(f"[AVISO] Nao foi possivel ler {bat_path}: {exc}")
            continue

        log("")
        log(f"--- Ordem indicada por {bat_path} ---")
        for line in bat_text.splitlines():
            match = re.match(r"^\s*copy\s+/b\s+(.+?)\s+([^\s]+)\s*$", line, re.I)
            if not match:
                continue

            source_expression, destination = match.groups()
            source_names = [
                token.strip().strip('"').replace("\\", "/").split("/")[-1]
                for token in source_expression.split("+")
                if token.strip()
            ]
            log(f"Destino indicado: {destination}")
            log(f"Ordem indicada: {source_names}")

            resolved = []
            valid = True
            for name in source_names:
                matches = by_basename.get(name, [])
                if len(matches) != 1:
                    log(f"[ERRO] Segmento ausente ou duplicado: {name} ({len(matches)} ocorrencias)")
                    valid = False
                    break
                resolved.append(matches[0])

            if valid and len(resolved) == 7:
                candidates.append((f"ordem do .bat: {bat_path}", resolved))
            elif valid:
                log(f"[AVISO] O .bat listou {len(resolved)} segmentos; eram esperados 7.")

    candidates.append(("ordem numerica dos segmentos", part_paths))

    reconstructed = "SONIC_RECONSTRUIDO.exe"
    matched = False
    for label, paths in candidates:
        temporary = reconstructed + ".tmp"
        try:
            with open(temporary, "wb") as output:
                for path in paths:
                    with open(path, "rb") as source:
                        while True:
                            chunk = source.read(1024 * 1024)
                            if not chunk:
                                break
                            output.write(chunk)
            size = os.path.getsize(temporary)
            digest = sha256(temporary)
            is_match = expected_hash is not None and digest == expected_hash
            log(f"[{'MATCH EXATO' if is_match else 'DIVERGENTE'}] {label}")
            log(f"  Tamanho: {size} bytes")
            log(f"  SHA-256: {digest}")
            if is_match:
                os.replace(temporary, reconstructed)
                matched = True
                break
        except OSError as exc:
            log(f"[FALHA] {label}: {exc}")
        finally:
            if os.path.exists(temporary):
                os.remove(temporary)

    log("")
    log(
        "RESULTADO: RECONSTRUCAO VALIDADA POR SHA-256"
        if matched else
        "RESULTADO: NAO FOI POSSIVEL VALIDAR A RECONSTRUCAO"
    )
    with open(report_path, "w", encoding="utf-8") as stream:
        stream.write("\n".join(lines) + "\n")

    return 0 if matched else 1


if __name__ == "__main__":
    sys.exit(main())
