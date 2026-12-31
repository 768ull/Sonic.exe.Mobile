#!/usr/bin/env python3
"""Make Sonic.EXE the only launcher target and boot directly into its game folder."""
from pathlib import Path

ROOT = Path("gmrunner")
BUNDLE_VERSION = "sonic-mobile-bundle-2"
manifest = ROOT / "android/app/src/main/AndroidManifest.xml"
gradle = ROOT / "android/app/build.gradle"
activity = ROOT / "android/app/src/main/java/org/gmrunner/app/GameActivity.java"
assets = ROOT / "android/app/src/main/assets/sonic"

# A distinct application ID avoids colliding with an independently installed gmRunner app.
g = gradle.read_text(encoding="utf-8")
old_id = "applicationId 'org.gmrunner.app'"
new_id = "applicationId 'com.sonicexe.mobile'"
if old_id in g:
    g = g.replace(old_id, new_id, 1)
elif new_id not in g:
    raise SystemExit("applicationId setting not found")
gradle.write_text(g, encoding="utf-8")

m = manifest.read_text(encoding="utf-8")
m = m.replace('android:label="gmRunner"', 'android:label="Sonic.EXE"')
# Keep the application classes under the unchanged namespace, even though the install ID is unique.
m = m.replace('android:name=".LauncherActivity"', 'android:name="org.gmrunner.app.LauncherActivity"')
m = m.replace('android:name=".GameActivity"', 'android:name="org.gmrunner.app.GameActivity"')
m = m.replace('android:name=".MenuActivity"', 'android:name="org.gmrunner.app.MenuActivity"')

launcher_intent = '''            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
'''
if launcher_intent not in m:
    raise SystemExit("Launcher intent filter not found")
m = m.replace(launcher_intent, "", 1)

old_game = '''        <activity
            android:name="org.gmrunner.app.GameActivity"
            android:process=":game"
            android:exported="false"
            android:theme="@android:style/Theme.Black.NoTitleBar.Fullscreen"
'''
new_game = '''        <activity
            android:name="org.gmrunner.app.GameActivity"
            android:process=":game"
            android:exported="true"
            android:screenOrientation="landscape"
            android:theme="@android:style/Theme.Black.NoTitleBar.Fullscreen"
'''
if old_game not in m:
    raise SystemExit("GameActivity manifest block not found")
m = m.replace(old_game, new_game, 1)
launcher_anchor = '''        <activity
            android:name="org.gmrunner.app.LauncherActivity"
            android:exported="true"
'''
if launcher_anchor not in m:
    raise SystemExit("LauncherActivity manifest block not found")
m = m.replace(launcher_anchor, '''        <activity
            android:name="org.gmrunner.app.LauncherActivity"
            android:exported="false"
''', 1)
game_activity_close = '''            android:preferMinimalPostProcessing="true" />
'''
game_activity_open = '''            android:preferMinimalPostProcessing="true" />
'''
if game_activity_close not in m:
    raise SystemExit("GameActivity closing manifest line not found")
m = m.replace(
    game_activity_close,
    '''            android:preferMinimalPostProcessing="true">
''' + launcher_intent + '''        </activity>
''',
    1
)
manifest.write_text(m, encoding="utf-8")

java = r'''package org.gmrunner.app;

import android.content.Intent;
import android.content.res.AssetManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;

import org.libsdl.app.SDLActivity;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;

// Sonic.EXE opens immediately. The original launcher/list is deliberately bypassed.
public class GameActivity extends SDLActivity {
    public static final String EXTRA_GAME = "game";
    private static final String GAME_ASSET_DIR = "sonic";
    private static final String GAME_FOLDER = "Sonic.exe";
    private static final String BUNDLE_VERSION = "sonic-mobile-bundle-2";

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        try {
            File game = installOriginalGame();
            Intent direct = new Intent(getIntent());
            direct.putExtra(EXTRA_GAME, game.getAbsolutePath());
            setIntent(direct);
        } catch (IOException e) {
            throw new IllegalStateException("Não foi possível preparar os arquivos originais do Sonic.EXE.", e);
        }
        super.onCreate(savedInstanceState);
    }

    private File gamesRoot() {
        if (Build.VERSION.SDK_INT >= 30 && Environment.isExternalStorageManager()) {
            File shared = new File(Environment.getExternalStorageDirectory(), "gmrunner");
            if (shared.exists() || shared.mkdirs()) return shared;
        }
        File own = getExternalFilesDir(null);
        return own != null ? own : getFilesDir();
    }

    private File installOriginalGame() throws IOException {
        File root = gamesRoot();
        if (!root.exists() && !root.mkdirs())
            throw new IOException("Não foi possível criar a pasta de dados do jogo.");

        File target = new File(root, GAME_FOLDER);
        File marker = new File(target, "sonic_bundle.version");
        if (target.isDirectory() && marker.isFile() && hasCompletePayload(target)) {
            String installed = readText(marker);
            if (BUNDLE_VERSION.equals(installed.trim())) return target;
        }

        File staging = new File(root, ".Sonic.exe.installing");
        deleteRecursively(staging);
        if (!staging.mkdirs() && !staging.isDirectory())
            throw new IOException("Não foi possível preparar a instalação do jogo.");

        copyAssetTree(GAME_ASSET_DIR, staging);
        writeText(new File(staging, "sonic_bundle.version"), BUNDLE_VERSION);
        if (!hasCompletePayload(staging))
            throw new IOException("O pacote original está incompleto: faltam data.win ou músicas OGG.");

        deleteRecursively(target);
        if (!staging.renameTo(target)) {
            copyDirectory(staging, target);
            deleteRecursively(staging);
        }
        return target;
    }

    private boolean hasCompletePayload(File folder) {
        File data = new File(folder, "data.win");
        File exe = new File(folder, "Sonic7.exe");
        File dll = new File(folder, "D3DX9_43.dll");
        File[] files = folder.listFiles();
        int ogg = 0;
        if (files != null) {
            for (File f : files) if (f.isFile() && f.getName().toLowerCase().endsWith(".ogg")) ogg++;
        }
        return data.isFile() && data.length() > 40_000_000L &&
               exe.isFile() && dll.isFile() && ogg == 14;
    }

    private void copyAssetTree(String assetPath, File destination) throws IOException {
        AssetManager manager = getAssets();
        String[] children = manager.list(assetPath);
        if (children == null || children.length == 0) {
            File parent = destination.getParentFile();
            if (parent != null && !parent.exists() && !parent.mkdirs())
                throw new IOException("Não foi possível criar " + parent);
            try (InputStream in = manager.open(assetPath);
                 FileOutputStream out = new FileOutputStream(destination)) {
                byte[] buffer = new byte[64 * 1024];
                int count;
                while ((count = in.read(buffer)) != -1) out.write(buffer, 0, count);
                out.getFD().sync();
            }
            return;
        }
        if (!destination.exists() && !destination.mkdirs())
            throw new IOException("Não foi possível criar " + destination);
        for (String child : children) {
            copyAssetTree(assetPath + "/" + child, new File(destination, child));
        }
    }

    private static void copyDirectory(File source, File destination) throws IOException {
        if (source.isDirectory()) {
            if (!destination.exists() && !destination.mkdirs())
                throw new IOException("Não foi possível criar " + destination);
            File[] children = source.listFiles();
            if (children != null) for (File child : children)
                copyDirectory(child, new File(destination, child.getName()));
        } else {
            try (InputStream in = new FileInputStream(source);
                 FileOutputStream out = new FileOutputStream(destination)) {
                byte[] buffer = new byte[64 * 1024];
                int count;
                while ((count = in.read(buffer)) != -1) out.write(buffer, 0, count);
                out.getFD().sync();
            }
        }
    }

    private static void writeText(File file, String text) throws IOException {
        try (FileOutputStream out = new FileOutputStream(file)) {
            out.write(text.getBytes(StandardCharsets.UTF_8));
            out.getFD().sync();
        }
    }

    private static String readText(File file) throws IOException {
        byte[] bytes = new byte[(int) file.length()];
        try (FileInputStream in = new FileInputStream(file)) {
            int at = 0;
            while (at < bytes.length) {
                int n = in.read(bytes, at, bytes.length - at);
                if (n < 0) break;
                at += n;
            }
            return new String(bytes, 0, at, StandardCharsets.UTF_8);
        }
    }

    private static void deleteRecursively(File file) throws IOException {
        if (!file.exists()) return;
        if (file.isDirectory()) {
            File[] children = file.listFiles();
            if (children != null) for (File child : children) deleteRecursively(child);
        }
        if (!file.delete()) throw new IOException("Não foi possível substituir " + file);
    }

    @Override
    protected String[] getLibraries() {
        return new String[] {"SDL2", "main"};
    }

    @Override
    protected String[] getArguments() {
        String game = getIntent().getStringExtra(EXTRA_GAME);
        return game == null ? new String[0] : new String[] {game};
    }

    public int[] safeInsets() {
        int[] out = new int[4];
        if (Build.VERSION.SDK_INT >= 28) {
            android.view.WindowInsets wi = getWindow().getDecorView().getRootWindowInsets();
            android.view.DisplayCutout c = wi == null ? null : wi.getDisplayCutout();
            if (c != null) {
                out[0] = c.getSafeInsetLeft();
                out[1] = c.getSafeInsetTop();
                out[2] = c.getSafeInsetRight();
                out[3] = c.getSafeInsetBottom();
            }
        }
        return out;
    }

    private static final int MENU_REQUEST = 1;

    public boolean showMenu(String json) {
        runOnUiThread(() -> startActivityForResult(
            new Intent(this, MenuActivity.class).putExtra(MenuActivity.EXTRA_JSON, json), MENU_REQUEST));
        return true;
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == MENU_REQUEST) nativeMenuResult(resultCode == MenuActivity.RESULT_EXIT ? 1 : 0);
    }

    private static native void nativeMenuResult(int result);

    @Override
    protected void onDestroy() {
        super.onDestroy();
        if (isFinishing()) android.os.Process.killProcess(android.os.Process.myPid());
    }
}
'''
activity.write_text(java, encoding="utf-8")
assets.mkdir(parents=True, exist_ok=True)
(assets / "sonic_bundle.version").write_text(BUNDLE_VERSION + "\n", encoding="utf-8")

print("Direct-boot Android configuration applied.")
print("Application ID: com.sonicexe.mobile")
print("Launcher component: org.gmrunner.app.GameActivity (no game-list screen)")
print("Game payload: copied from APK assets into the exact folder expected by GMRunner")
