using System;
using System.IO;
using System.Collections.Generic;
using UndertaleModLib;
using UndertaleModLib.Models;

EnsureDataLoaded();

string outputDir = Path.Combine(Directory.GetCurrentDirectory(), "analysis_dump", "Sounds");
Directory.CreateDirectory(outputDir);

int exported = 0;
int skipped = 0;
Dictionary<string, IList<UndertaleEmbeddedAudio>> loadedGroups = new();

IList<UndertaleEmbeddedAudio> LoadGroup(UndertaleSound sound)
{
    string groupName = sound.AudioGroup != null ? sound.AudioGroup.Name.Content : "audiogroup" + sound.GroupID;
    if (loadedGroups.ContainsKey(groupName))
        return loadedGroups[groupName];

    string relativePath = sound.AudioGroup != null && !string.IsNullOrEmpty(sound.AudioGroup.Path.Content)
        ? sound.AudioGroup.Path.Content
        : "audiogroup" + sound.GroupID + ".dat";
    string groupPath = Path.Combine(Directory.GetCurrentDirectory(), "assets", relativePath);
    if (!File.Exists(groupPath))
        return null;

    try
    {
        using FileStream input = new(groupPath, FileMode.Open, FileAccess.Read);
        UndertaleData data = UndertaleIO.Read(input, (warning, _) => { });
        loadedGroups[groupName] = data.EmbeddedAudio;
        return data.EmbeddedAudio;
    }
    catch
    {
        return null;
    }
}

string SafeName(string value)
{
    foreach (char c in Path.GetInvalidFileNameChars())
        value = value.Replace(c, '_');
    return value;
}

foreach (UndertaleSound sound in Data.Sounds)
{
    if (sound == null)
    {
        skipped++;
        continue;
    }

    byte[] bytes = null;
    if (sound.AudioFile != null)
        bytes = sound.AudioFile.Data;
    else if (sound.GroupID > Data.GetBuiltinSoundGroupID())
    {
        IList<UndertaleEmbeddedAudio> group = LoadGroup(sound);
        if (group != null && sound.AudioID >= 0 && sound.AudioID < group.Count)
            bytes = group[sound.AudioID].Data;
    }

    if (bytes == null || bytes.Length == 0)
    {
        skipped++;
        continue;
    }

    bool compressed = sound.Flags.HasFlag(UndertaleSound.AudioEntryFlags.IsCompressed);
    string extension = compressed ? ".ogg" : ".wav";
    string target = Path.Combine(outputDir, SafeName(sound.Name.Content) + extension);
    File.WriteAllBytes(target, bytes);
    exported++;
}

File.WriteAllText(
    Path.Combine(outputDir, "export_report.txt"),
    "Sons encontrados: " + Data.Sounds.Count + Environment.NewLine +
    "Sons exportados: " + exported + Environment.NewLine +
    "Sons sem dados internos/grupo disponivel: " + skipped + Environment.NewLine
);
ScriptMessage("Exportacao de audio concluida: " + exported + " exportados; " + skipped + " sem dados.");
