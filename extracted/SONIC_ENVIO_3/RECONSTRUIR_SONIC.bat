@echo off
cd /d "%~dp0"
copy /b SONIC.EXE.part001+SONIC.EXE.part002+SONIC.EXE.part003+SONIC.EXE.part004+SONIC.EXE.part005+SONIC.EXE.part006+SONIC.EXE.part007 SONIC.EXE
if errorlevel 1 (
  echo ERRO: nao foi possivel reconstruir o arquivo.
) else (
  echo Arquivo SONIC.EXE reconstruido.
)
pause
