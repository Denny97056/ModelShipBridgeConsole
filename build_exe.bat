@echo off
rem Build ModelShipController.exe (one file, no console). Needs: pip install paramiko pyinstaller pillow
cd /d "%~dp0"
python make_icon.py
python -m PyInstaller --noconfirm --onefile --windowed --name ModelShipController --icon icon.ico ^
  --add-data "boat_agent.py;." --add-data "icon.ico;." boat_gui.py
copy /y dist\ModelShipController.exe . >nul
echo Done: ModelShipController.exe
