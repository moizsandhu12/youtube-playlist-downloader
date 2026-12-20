@echo off
setlocal
python -m venv .venv
call .venv\Scripts\activate.bat
pip install -r requirements.txt pyinstaller
python build.py
echo.
echo Build finished! Check the dist\ folder for "YouTube Playlist Downloader.exe".
pause
