@echo off
"%~dp0radon-host.exe" --low-resource
if errorlevel 1 pause
