@echo off
rem One-time setup for making your own characters. It uses the Python inside Blender, so you install no Python.
rem What it does, step by step, is in setup.py beside this file. It asks before it downloads anything.
setlocal
set "BPY="
for /d %%B in ("%ProgramFiles%\Blender Foundation\Blender 5*") do for /d %%V in ("%%B\5.*") do if exist "%%V\python\bin\python.exe" (set "BPY=%%V\python\bin\python.exe" & set "BEXE=%%B\blender.exe")
if not defined BPY (
  echo Blender 5 was not found. It is free: get it from https://www.blender.org/download/ , install it, and start this again.
  pause & exit /b 1
)
"%BPY%" -I "%~dp0setup.py" "%BEXE%"
pause
