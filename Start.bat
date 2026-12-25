@echo off
cd /d "%~dp0"
python -c "import PIL, tkinter" 2>nul || python -m pip install pillow
python wallsplit_gui.pyw
if errorlevel 1 pause
