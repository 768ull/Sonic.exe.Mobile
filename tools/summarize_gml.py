#!/usr/bin/env python3
import re
from pathlib import Path

ROOT = Path("analysis_dump")
CODE = ROOT / "CodeEntries"


def safe_read(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return f"[ERRO AO LER: {exc}]"


def main():
    code_files = sorted(CODE.glob("*.gml")) if CODE.exists() else []
    sprite_dir = ROOT / "Sprites"
    texture_dir = ROOT / "EmbeddedTextures"
    sound_dir = ROOT / "Sounds"
    sprite_files = sorted(sprite_dir.glob("*.png")) if sprite_dir.exists() else []
    texture_files = sorted(texture_dir.glob("*.png")) if texture_dir.exists() else []
    sound_files = sorted(sound_dir.glob("*")) if sound_dir.exists() else []

    failed = []
    for path in code_files:
        content = safe_read(path)
        if "DECOMPILER FAILED" in content or "decompiler failed" in content.lower():
            failed.append(path.name)

    lines = [
        "SONIC.EXE / data.win - ANALISE DE CODIGO E RECURSOS",
        "",
        f"Entradas GML exportadas: {len(code_files)}",
        f"Falhas de decompilacao identificadas: {len(failed)}",
        f"Imagens de sprites exportadas: {len(sprite_files)}",
        f"Paginas de textura exportadas: {len(texture_files)}",
        f"Arquivos de audio exportados: {len(sound_files)}",
        "",
        "ARQUIVOS GML COM FALHA",
        *(f"  {name}" for name in failed[:200]),
        "",
        "ENTRADAS GML IMPORTANTES",
    ]

    selected_terms = (
        "obj_playerMain", "obj_touchControl", "obj_selectCursor",
        "obj_select1", "obj_hudKnuxPunch", "obj_tailsSpriteMask",
        "obj_knuxSpriteMask", "obj_robotnikSpriteMask",
        "obj_tailsJumpMask", "obj_knuxJumpMask",
        "rm_select", "rm_stgHill", "rm_stgHide", "rm_stgYCR",
        "rm_stgRobotnik", "rm_stgHidden", "rm_stgV5",
    )
    selected = [
        path for path in code_files
        if any(term.lower() in path.name.lower() for term in selected_terms)
    ]

    if not selected:
        lines.append("  Nenhuma das entradas-chave foi exportada.")
    for path in selected:
        lines.extend(["", "=" * 78, path.name, "=" * 78, safe_read(path)])

    lines.extend(["", "OUTRAS ENTRADAS QUE REFERENCIAM CONTROLES OU PERSONAGENS"])
    pattern = re.compile(
        r"keyboard_check|keyboard_check_pressed|keyboard_check_released|"
        r"vk(up|down|left|right|enter)|touch|mouse_|punch|jump|"
        r"robotnik|tails|knux",
        re.IGNORECASE,
    )
    selected_names = {path.name for path in selected}
    count = 0
    for path in code_files:
        if path.name in selected_names:
            continue
        content = safe_read(path)
        hits = [line.strip() for line in content.splitlines() if pattern.search(line)]
        if hits:
            lines.append(f"  {path.name}")
            lines.extend(f"    {hit[:240]}" for hit in hits[:12])
            count += 1
            if count >= 160:
                lines.append("  [lista limitada a 160 entradas adicionais]")
                break

    lines.extend(["", "SPRITES COM NOMES RELACIONADOS AOS PERSONAGENS E CONTROLES"])
    sprite_names = sorted({path.stem for path in sprite_files})
    sprite_pattern = re.compile(
        r"tails|knux|robotnik|sonic|select|touch|hud|jump|punch|hidden|v5",
        re.IGNORECASE,
    )
    lines.extend(f"  {name}" for name in sprite_names if sprite_pattern.search(name))

    lines.extend(["", "SALAS IDENTIFICADAS NO JOGO"])
    for name in (
        "rm_startup", "rm_titleScreen", "rm_select1", "rm_select2", "rm_select3",
        "rm_stgHill", "rm_stgHide", "rm_stgYCR", "rm_stgRobotnik",
        "rm_stgHidden0", "rm_stgHidden1", "rm_stgHidden2", "rm_stgV5",
        "rm_round2", "rm_IAMGOD",
    ):
        lines.append(f"  {name}")

    lines.extend(["", "ARQUIVOS DE AUDIO EXPORTADOS"])
    lines.extend(f"  {path.name}" for path in sound_files[:200])

    Path("gml_analysis_report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"GML entries={len(code_files)}; failed={len(failed)}; selected={len(selected)}")
    print(f"sprites={len(sprite_files)}; textures={len(texture_files)}; sounds={len(sound_files)}")


if __name__ == "__main__":
    main()
