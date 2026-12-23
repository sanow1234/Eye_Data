@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" python -m venv .venv
if not exist "%PY%" goto failed
"%PY%" -m pip install opencv-python || goto failed
"%PY%" Smart_Rest_System\camera.py || goto failed
"%PY%" -m pip install -r Smart_Rest_System\requirements.txt || goto failed
"%PY%" -m pip check || goto failed
"%PY%" -c "import cv2, mediapipe, serial, matplotlib; print('Libraries OK')" || goto failed
pause
exit /b 0
:failed
echo Setup incomplete. Check the error above.
pause
exit /b 1
