using System;
using System.IO;
using UndertaleModLib;
using UndertaleModLib.Models;

EnsureDataLoaded();

byte originalVersion = Data.GeneralInfo.BytecodeVersion;
if (originalVersion != 13)
    throw new InvalidOperationException("Esperado bytecode 13, encontrado " + originalVersion);

Data.GeneralInfo.BytecodeVersion = 15;

// The original file is not modified: the CLI writes a separate normalized copy.
string report = Path.Combine(Directory.GetCurrentDirectory(), "bytecode_upgrade_report.txt");
File.WriteAllText(
    report,
    "Original bytecode: " + originalVersion + Environment.NewLine +
    "Output bytecode: " + Data.GeneralInfo.BytecodeVersion + Environment.NewLine +
    "Code entries: " + Data.Code.Count + Environment.NewLine +
    "Sprites: " + Data.Sprites.Count + Environment.NewLine +
    "Rooms: " + Data.Rooms.Count + Environment.NewLine +
    "Audio entries: " + Data.Sounds.Count + Environment.NewLine
);
ScriptMessage("Formato bytecode atualizado para 15; o arquivo de origem nao foi alterado.");
