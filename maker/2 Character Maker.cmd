@echo off
rem Start this before you skate when you want to make your own character. It runs beside the game and stops by itself after it.
if not exist "%~dp0settings.json" ( echo Run "1 One-time setup" first. & pause & exit /b 1 )
set /p BPY=<"%~dp0python.txt"
echo The character maker is running. You can start ReSkate now. Leave this window open.
"%BPY%" "%~dp0helper.py"
if errorlevel 1 pause
