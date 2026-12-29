@echo off
setlocal
set "SUNDAY_PAY_CINEMA=%~dp0SundayPay\Playback"
start "" "%~dp0CosmicConflict.exe" -- --sunday-pay
