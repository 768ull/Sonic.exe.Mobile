#!/usr/bin/env python3
"""Compare original installer ROOM instances with the loose Release data.win."""
from __future__ import annotations

import argparse
import hashlib
import struct
from pathlib import Path


def u32(data: bytes, offset: int) -> int:
    return struct.unpack_from("<I", data, offset)[0]


def cstring(data: bytes, offset: int) -> str:
    if offset <= 0 or offset >= len(data):
        return "<invalid-string-pointer>"
    end = data.find(b"\0", offset)
    if end < 0:
        end = len(data)
    return data[offset:end].decode("utf-8", errors="replace")


def chunk(data: bytes, wanted: str) -> tuple[int, int]:
    offset = 8
    while offset + 8 <= len(data):
        name = data[offset:offset + 4].decode("ascii", errors="replace")
        size = u32(data, offset + 4)
        if name == wanted:
            return offset + 8, size
        offset += 8 + size
    raise ValueError(f"Chunk {wanted} not found")


def pointer_list(data: bytes, offset: int) -> list[int]:
    count = u32(data, offset)
    if count > 1_000_000:
        raise ValueError(f"Unreasonable pointer count {count} at {offset:#x}")
    return list(struct.unpack_from("<" + "I" * count, data, offset + 4)) if count else []


def object_names(data: bytes) -> list[str]:
    offset, _ = chunk(data, "OBJT")
    result = []
    for object_pointer in pointer_list(data, offset):
        name_pointer = u32(data, object_pointer)
        result.append(cstring(data, name_pointer))
    return result


def parse_rooms(data: bytes) -> tuple[int, int, dict[str, dict]]:
    offset, size = chunk(data, "ROOM")
    result: dict[str, dict] = {}
    names = object_names(data)
    for room_pointer in pointer_list(data, offset):
        name_pointer = u32(data, room_pointer)
        room_name = cstring(data, name_pointer)
        width, height = struct.unpack_from("<II", data, room_pointer + 8)
        objects_pointer = u32(data, room_pointer + 48)  # GMS 1 room GameObjects pointer
        objects = {}
        if objects_pointer:
            for instance_pointer in pointer_list(data, objects_pointer):
                x, y, object_index, instance_id = struct.unpack_from("<iiII", data, instance_pointer)
                object_name = names[object_index] if object_index < len(names) else f"object_index_{object_index}"
                objects[instance_id] = {
                    "name": object_name,
                    "x": x,
                    "y": y,
                    "object_index": object_index,
                    "pointer": instance_pointer,
                    "record": data[instance_pointer:instance_pointer + 36],
                }
        result[room_name] = {"width": width, "height": height, "objects": objects}
    return offset, size, result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--original", type=Path, required=True)
    parser.add_argument("--release", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    original = args.original.read_bytes()
    release = args.release.read_bytes()
    original_offset, original_size, a_rooms = parse_rooms(original)
    release_offset, release_size, b_rooms = parse_rooms(release)
    a_chunk = original[original_offset:original_offset + original_size]
    b_chunk = release[release_offset:release_offset + release_size]
    byte_diffs = [i for i, (a, b) in enumerate(zip(a_chunk, b_chunk)) if a != b]
    if len(a_chunk) != len(b_chunk):
        raise SystemExit("ROOM chunk sizes differ; parser comparison cannot be trusted.")

    lines = [
        "COMPARAÇÃO DAS SALAS: data.win embutido no SONIC.EXE x data.win solto do Release",
        f"Original instalado: {args.original}",
        f"Release solto: {args.release}",
        f"Salas no instalador: {len(a_rooms)}",
        f"Salas no Release: {len(b_rooms)}",
        f"Tamanho de cada ROOM chunk: {len(a_chunk)} bytes",
        f"Bytes diferentes no ROOM chunk: {len(byte_diffs)}",
        f"SHA-256 ROOM (instalador): {hashlib.sha256(a_chunk).hexdigest()}",
        f"SHA-256 ROOM (Release): {hashlib.sha256(b_chunk).hexdigest()}",
        "",
    ]
    changed_instance_records = []
    changed_rooms = []
    for room_name in sorted(set(a_rooms) | set(b_rooms)):
        a = a_rooms.get(room_name, {"width": None, "height": None, "objects": {}})
        b = b_rooms.get(room_name, {"width": None, "height": None, "objects": {}})
        if a["width"] != b["width"] or a["height"] != b["height"]:
            lines.append(f"SALA {room_name}: dimensões {a['width']}x{a['height']} -> {b['width']}x{b['height']}")
            changed_rooms.append(room_name)
        for instance_id in sorted(set(a["objects"]) | set(b["objects"])):
            ai = a["objects"].get(instance_id)
            bi = b["objects"].get(instance_id)
            if ai == bi:
                continue
            changed_rooms.append(room_name)
            if ai is None or bi is None:
                lines.append(f"SALA {room_name}: instância {instance_id} foi adicionada/removida")
                continue
            changed_instance_records.append((ai["pointer"], ai["pointer"] + 36))
            fields = []
            for field in ("name", "x", "y", "object_index"):
                if ai[field] != bi[field]:
                    fields.append(f"{field}: {ai[field]} -> {bi[field]}")
            lines.append(
                f"SALA {room_name} ({a['width']}x{a['height']}): "
                f"instância {instance_id} ({ai['name']}): " + "; ".join(fields)
            )

    covered = sum(
        1 for relative in byte_diffs
        if any(start <= original_offset + relative < end for start, end in changed_instance_records)
    )
    lines.extend([
        "",
        f"Salas com alterações detectadas: {len(set(changed_rooms))}",
        f"Bytes diferentes cobertos por registros de instâncias: {covered}/{len(byte_diffs)}",
        "Os dados GML foram comparados separadamente no gml_version_comparison.txt.",
    ])
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
