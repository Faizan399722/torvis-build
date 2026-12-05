@echo off
title Building DEXTOR.exe
echo ============================================
echo   TORVIS (JARVIS) - Native Edition  ^|  EXE builder
echo   BUILD 19 - same config as auto-py-to-exe-config.json
echo   and the GitHub workflow (.github/workflows/build-exe.yml)
echo ============================================
python --version >nul 2>&1 || (echo Python not found. Install Python 3.12 from python.org and tick "Add to PATH". & pause & exit /b 1)
echo Installing what the app needs...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
echo Building DEXTOR.exe (this takes a minute or two)...
python -m PyInstaller --noconfirm --onefile --windowed --name DEXTOR --icon icon.ico --add-data "jarvis-hud.html;." --add-data "icon.ico;." --add-data "icon.png;." --add-data "backend.py;." --add-data "jarvis_build14.py;." --add-data "jarvis_build15.py;." --add-data "jarvis_build16.py;." --add-data "jarvis_build17.py;." --add-data "jarvis_build18.py;." --add-data "jarvis_build19.py;." --add-data "jarvis_build20.py;." --add-data "jarvis_build21.py;." --add-data "jarvis_build23.py;." --add-data "jarvis_build24.py;." --add-data "jarvis_build25.py;." --add-data "jarvis_build26.py;." --add-data "jarvis_build27.py;." --add-data "jarvis_build28.py;." --add-data "jarvis_build30.py;." --add-data "jarvis_build31.py;." --add-data "jarvis_build32.py;." --add-data "jarvis_build33.py;." --add-data "jarvis_build34.py;." --add-data "jarvis_build35.py;." --add-data "jarvis_build36.py;." --add-data "jarvis_build37.py;." --add-data "jarvis_build38.py;." --add-data "dextor-mini.html;." --add-data "dextor-cat.html;." --add-data "three.min.js;." --add-data "dextor-character.png;." --add-data "dextor-character-pixel.png;." --add-data "dextor-part-head.png;." --add-data "dextor-part-body.png;." --add-data "dextor-part-armL.png;." --add-data "dextor-part-armR.png;." --add-data "dextor-part-legs.png;." --add-data "dextor-part-tail.png;." --add-data "dextor-part-head-sleep.png;." --add-data "requirements.txt;." --collect-all webview --collect-all pystray --collect-all pyttsx3 --hidden-import pyttsx3.drivers.sapi5 --hidden-import speech_recognition --hidden-import pyaudio --hidden-import pystray --hidden-import comtypes --hidden-import PIL --hidden-import cv2 --hidden-import googleapiclient.discovery --hidden-import googleapiclient.http --hidden-import google.oauth2.credentials --hidden-import google_auth_oauthlib.flow --hidden-import pyautogui --hidden-import backend --hidden-import jarvis_build14 --hidden-import jarvis_build15 --hidden-import jarvis_build16 --hidden-import jarvis_build17 --hidden-import jarvis_build18 --hidden-import jarvis_build19 --hidden-import jarvis_build20 --hidden-import jarvis_build21 --hidden-import jarvis_build23 --hidden-import jarvis_build24 --hidden-import jarvis_build25 --hidden-import jarvis_build26 --hidden-import jarvis_build27 --hidden-import jarvis_build28 --hidden-import jarvis_build30 --hidden-import jarvis_build31 --hidden-import jarvis_build32 --hidden-import jarvis_build33 --hidden-import jarvis_build34 --hidden-import jarvis_build35 --hidden-import jarvis_build36 --hidden-import jarvis_build37 --hidden-import jarvis_build38 --hidden-import edge_tts jarvis.py
echo.
echo DONE!  Your app is here:  dist\DEXTOR.exe
echo You can move DEXTOR.exe anywhere - Desktop, USB, another PC.
pause
