@echo off
rem Portable package: the diagnostics script is embedded in qizai.exe.
start "" "%~dp0qizai.exe" --collect-diagnostics
