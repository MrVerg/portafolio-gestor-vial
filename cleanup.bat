@echo off
echo Matando procesos Python y ejecutables antiguos...
taskkill /F /IM python.exe 2>nul
taskkill /F /IM GestorVialDiguillin.exe 2>nul
timeout /t 2 /nobreak >nul
echo Procesos eliminados.
echo.
echo Ahora puedes ejecutar build_exe.bat
pause
