@echo off
cd /d "%~dp0"
if not exist .venv python -m venv .venv
call .venv\Scripts\activate.bat
pip install -r requirements.txt
if not exist icon.ico python make_icon.py
pyinstaller --noconfirm --onefile --windowed --name ZwiftClickMapper --icon icon.ico --add-data "icon.ico;." --collect-all bleak --collect-all winrt --collect-all customtkinter --collect-all pystray main.py
echo.
echo Gotowe: dist\ZwiftClickMapper.exe
