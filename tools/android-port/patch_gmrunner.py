#!/usr/bin/env python3
"""Patch GMRunner with GameMaker's legacy YoYo_AddVirtualKey touch zones."""
from pathlib import Path

ROOT = Path("gmrunner")
def patch(rel: str, replacements: list[tuple[str, str]]) -> None:
    path = ROOT / rel
    source = path.read_text(encoding="utf-8")
    for old, new in replacements:
        if old not in source:
            raise SystemExit(f"Patch anchor not found in {rel}: {old[:120]!r}")
        source = source.replace(old, new, 1)
    path.write_text(source, encoding="utf-8")

patch("src/runtime/Input.h", [
    (
        '#include <cstdint>\n#include <cstring>\n#include <string>\n',
        '#include <array>\n#include <cmath>\n#include <cstdint>\n#include <cstring>\n#include <string>\n#include <vector>\n',
    ),
    (
        '    } touches[kTouches];\n\n    Input() {\n        for (int i = 0; i < kKeys; i++) map[i] = i;\n    }\n\n    void keyEvent(int vk, bool isDown) {\n        if (vk <= 1 || vk >= kKeys) return;\n        if (isDown && !raw[vk]) rawPressLatch[vk] = true;\n        if (!isDown && raw[vk]) rawReleaseLatch[vk] = true;\n        raw[vk] = isDown;\n        if (isDown) lastKey = vk;\n    }\n',
        r'''    } touches[kTouches];

    // GameMaker Studio 1's YoYo_AddVirtualKey: rectangles are registered in GUI space
    // by the game's Draw GUI event and captured independently by each finger.
    struct VirtualKey {
        double x = 0, y = 0, w = 0, h = 0;
        int vk = 0, id = 0;
    };
    std::vector<VirtualKey> virtualKeys;
    std::array<int, kTouches> virtualTouchKey{};
    std::array<int, kKeys> virtualKeyRefs{};
    std::array<bool, kKeys> physicalRaw{};
    int nextVirtualKeyId = 1;

    Input() {
        for (int i = 0; i < kKeys; i++) map[i] = i;
        virtualTouchKey.fill(-1);
    }

    void updateRawKey(int vk) {
        bool before = raw[vk];
        bool after = physicalRaw[vk] || virtualKeyRefs[vk] > 0;
        if (after && !before) rawPressLatch[vk] = true;
        if (!after && before) rawReleaseLatch[vk] = true;
        raw[vk] = after;
        if (after) lastKey = vk;
    }

    void keyEvent(int vk, bool isDown) {
        if (vk <= 1 || vk >= kKeys) return;
        physicalRaw[vk] = isDown;
        updateRawKey(vk);
    }

    int addVirtualKey(double x, double y, double w, double h, int vk) {
        // YoYo's key 1 means vk_anykey; represent it with a real key so the normal
        // per-step any-key aggregation sees both down and pressed transitions.
        int mapped = vk == VK_ANYKEY ? kKeys - 1 : vk;
        if (mapped < 2 || mapped >= kKeys || w == 0 || h == 0) return -1;
        if (w < 0) { x += w; w = -w; }
        if (h < 0) { y += h; h = -h; }
        for (VirtualKey& zone : virtualKeys) {
            if (zone.vk == mapped && std::fabs(zone.x - x) < 0.01 &&
                std::fabs(zone.y - y) < 0.01 && std::fabs(zone.w - w) < 0.01 &&
                std::fabs(zone.h - h) < 0.01) {
                return zone.id;  // Draw GUI runs every frame; don't accumulate duplicates.
            }
        }
        int id = nextVirtualKeyId++;
        virtualKeys.push_back({x, y, w, h, mapped, id});
        return id;
    }

    int virtualKeyAt(double x, double y) const {
        for (auto it = virtualKeys.rbegin(); it != virtualKeys.rend(); ++it) {
            if (x >= it->x && y >= it->y && x < it->x + it->w && y < it->y + it->h)
                return it->vk;
        }
        return -1;
    }

    bool virtualKeyEvent(int device, double x, double y, bool isDown, bool canBegin) {
        if (device < 0 || device >= kTouches) return false;
        int& held = virtualTouchKey[device];
        if (!isDown) {
            if (held < 0) return false;
            if (virtualKeyRefs[held] > 0) --virtualKeyRefs[held];
            updateRawKey(held);
            held = -1;
            return true;
        }
        if (held >= 0) return true;
        if (!canBegin) return false;
        int key = virtualKeyAt(x, y);
        if (key < 2 || key >= kKeys) return false;
        held = key;
        ++virtualKeyRefs[key];
        updateRawKey(key);
        return true;
    }

    void clearVirtualKeys() {
        for (int& held : virtualTouchKey) {
            if (held < 0) continue;
            if (virtualKeyRefs[held] > 0) --virtualKeyRefs[held];
            updateRawKey(held);
            held = -1;
        }
        virtualKeys.clear();
        nextVirtualKeyId = 1;
    }
'''
    ),
    (
        '        std::memset(raw, 0, sizeof raw);\n        for (auto& p : pads) {\n',
        '        std::memset(raw, 0, sizeof raw);\n        std::memset(rawPressLatch, 0, sizeof rawPressLatch);\n        std::memset(rawReleaseLatch, 0, sizeof rawReleaseLatch);\n        physicalRaw.fill(false);\n        virtualKeyRefs.fill(0);\n        virtualTouchKey.fill(-1);\n        virtualKeys.clear();\n        nextVirtualKeyId = 1;\n        for (auto& p : pads) {\n'
    ),
])

patch("src/runtime/lib/AudioInputLib.cpp", [
    (
        '// ---- keyboard\n// Key codes outside 0-255 (games store unbound controls as -4, noone) are never down, as in GameMaker; mapping them to 0 (vk_nokey) made them "pressed" whenever every key was released.\n',
        '// ---- keyboard\n// GameMaker Studio 1 touch overlays register GUI-space rectangles that act as held keys.\nGMFN(YoYo_AddVirtualKey) {\n    if (argc < 5) return Value(-1.0);\n    return Value(static_cast<double>(rt.input.addVirtualKey(D(0), D(1), D(2), D(3), I(4))));\n}\n\n// Key codes outside 0-255 (games store unbound controls as -4, noone) are never down, as in GameMaker; mapping them to 0 (vk_nokey) made them "pressed" whenever every key was released.\n'
    ),
    (
        'void registerInputBuiltins(Runner& rt) {\n    GMREG(keyboard_check);',
        'void registerInputBuiltins(Runner& rt) {\n    GMREG(YoYo_AddVirtualKey);\n    GMREG(keyboard_check);'
    ),
])

patch("src/platform/sdl/HostInput.cpp", [
    (
        '            bool down = e.type != SDL_FINGERUP;\n            if (slot == 0) {\n',
        '''            bool down = e.type != SDL_FINGERUP;
            double gx = 0, gy = 0;
            rt.gfx->windowToGui(wx, wy, gx, gy);
            bool virtualKey = rt.input.virtualKeyEvent(slot, gx, gy, down, e.type == SDL_FINGERDOWN);
            if (virtualKey) {
                if (!down) fingerUsed[slot] = false;
                vmActive = false;
                break;  // The original game owns this touch through YoYo_AddVirtualKey.
            }
            if (slot == 0) {
'''
    ),
])

patch("src/runtime/Runner.cpp", [
    (
        '    const Room& rm = dw.rooms[r];\n    room = r;\n',
        '    input.clearVirtualKeys();  // touch zones belong to the room that registered them\n    const Room& rm = dw.rooms[r];\n    room = r;\n'
    ),
])

print("GMRunner patched: YoYo_AddVirtualKey, multi-touch key references, GUI-space hit testing, and room cleanup.")
