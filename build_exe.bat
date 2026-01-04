@echo off
echo Iniciando compilacion...
python -m PyInstaller --noconfirm --clean GestorVialDiguillin.spec
echo Compilacion finalizada.
echo El ejecutable esta en la carpeta dist/
pause
