@echo off
title TollGuard AI - Toll Plaza Control Center
cd /d "%~dp0"
echo Starting Toll Plaza Traffic Violation Enforcement System...
python run_dashboard.py
pause
