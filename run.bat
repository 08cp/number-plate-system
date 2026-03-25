@echo off
echo =======================================================
echo     Starting Number Plate Detection System
echo =======================================================
echo.
echo Please wait while the AI models load...
echo Do not close this window while you are using the app!
echo.

:: Open the browser slightly delayed in the background so server has time to bind
start "" cmd /c "timeout /t 4 /nobreak > NUL & start http://127.0.0.1:5000"

:: Start the python server
python app.py

pause
