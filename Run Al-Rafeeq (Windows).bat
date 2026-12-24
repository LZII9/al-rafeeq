@echo off
cd /d "%~dp0"
title Al-Rafeeq
echo Installing requirements (first time only)...
python -m pip install -r requirements.txt
echo Starting Al-Rafeeq...
python -m streamlit run app.py
pause
