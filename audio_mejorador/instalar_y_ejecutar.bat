@echo off
echo ============================================
echo   Instalando dependencias...
echo ============================================
pip install -r requirements.txt
echo.
echo ============================================
echo   Iniciando Mejorador de Audio con IA...
echo ============================================
python mejorar_audio.py
pause
