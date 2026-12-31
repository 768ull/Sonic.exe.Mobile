#!/usr/bin/env python3
"""Audit every Sonic.EXE release asset and compare all duplicate payload copies."""
from __future__ import annotations

import hashlib
import zipfile
from pathlib import Path

ROOT = Path(".")
ASSETS = ROOT / "assets"
EXTRACTED = ROOT / "extracted"
CAB = ASSETS / "installer_payload"


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def line(report: list[str], text: str = "") -> None:
    report.append(text)


def inspect_zip(path: Path, report: list[str]) -> list[tuple[str, int, str]]:
    line(report, f"ZIP: {path} ({path.stat().st_size} bytes, sha256 {sha(path)})")
    with zipfile.ZipFile(path) as archive:
        bad = archive.testzip()
        if bad:
            raise SystemExit(f"CRC error in {path}: {bad}")
        members = []
        for info in archive.infolist():
            if info.is_dir():
                continue
            data = archive.read(info.filename)
            members.append((info.filename, len(data), hashlib.sha256(data).hexdigest()))
            line(report, f"  {info.filename} | {len(data)} bytes | sha256 {members[-1][2]}")
        line(report, f"  CRC: OK; arquivos: {len(members)}")
        line(report)
        return members


def main() -> None:
    report: list[str] = ["AUDITORIA DOS ARQUIVOS DO PRÉ-LANÇAMENTO SONIC", ""]
    sources = [
        ASSETS / "SONIC_ENVIO_1.zip",
        ASSETS / "SONIC_ENVIO_2.zip",
        ASSETS / "SONIC_ENVIO_3.zip",
        ASSETS / "SONIC_TRES_PACOTES.zip",
    ]
    all_members: dict[str, list[tuple[str, int, str]]] = {}
    for path in sources:
        if not path.is_file():
            raise SystemExit(f"Release asset missing: {path}")
        all_members[path.name] = inspect_zip(path, report)

    line(report, "ARQUIVOS INDIVIDUAIS DO RELEASE")
    standalones = ["SONIC.EXE", "Sonic7.exe", "data.win"]
    for name in standalones:
        path = ASSETS / ("data.win.release" if name == "data.win" and (ASSETS / "data.win.release").is_file() else name)
        if not path.is_file():
            raise SystemExit(f"Release asset missing: {path}")
        line(report, f"{name} AVULSO: {path.stat().st_size} bytes | sha256 {sha(path)}")

    parts = sorted(EXTRACTED.glob("**/SONIC.EXE.part*"),
                   key=lambda p: int(p.name.rsplit("part", 1)[1]))
    reconstructed = b"".join(p.read_bytes() for p in parts)
    original_exe = ASSETS / "SONIC.EXE"
    line(report)
    line(report, "RECONSTRUÇÃO DOS TRÊS PACOTES DIVIDIDOS")
    line(report, f"Segmentos encontrados: {len(parts)}")
    line(report, f"SHA-256 concatenado: {hashlib.sha256(reconstructed).hexdigest()}")
    line(report, f"SHA-256 SONIC.EXE separado: {sha(original_exe)}")
    line(report, f"Concatenado idêntico ao SONIC.EXE: {hashlib.sha256(reconstructed).hexdigest() == sha(original_exe)}")

    line(report)
    line(report, "COMPARAÇÃO DOS ARQUIVOS AVULSOS COM O CABINET EXTRAÍDO")
    for name in ("Sonic7.exe", "data.win"):
        external = ASSETS / ("data.win.release" if name == "data.win" and (ASSETS / "data.win.release").is_file() else name)
        inside = CAB / name
        if inside.is_file():
            same = sha(external) == sha(inside)
            line(report, f"{name}: avulso={sha(external)} | CABINET={sha(inside)} | idênticos={same}")
        else:
            line(report, f"{name}: não encontrado dentro do CABINET")

    line(report)
    line(report, "COMPARAÇÃO DE MEMBROS DO ZIP COM OS ARQUIVOS DO CABINET")
    combined_names = all_members["SONIC_TRES_PACOTES.zip"]
    by_leaf: dict[str, list[tuple[str, int, str]]] = {}
    for member in combined_names:
        by_leaf.setdefault(Path(member[0]).name, []).append(member)
    for name in ["SONIC.EXE", "Sonic7.exe", "data.win", "D3DX9_43.dll"]:
        entries = by_leaf.get(name, [])
        if not entries:
            line(report, f"{name}: não consta no ZIP combinado")
            continue
        cab = CAB / name
        for member, size, digest in entries:
            same = cab.is_file() and digest == sha(cab)
            line(report, f"{member}: {size} bytes | sha256 {digest} | igual ao CABINET={same}")

    report_path = ROOT / "release_assets_audit.txt"
    report_path.write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))


if __name__ == "__main__":
    main()
