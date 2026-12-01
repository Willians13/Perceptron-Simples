@echo off
REM Abre o app de monitoramento. Funciona sem internet depois do instalar.bat.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo O ambiente ainda nao foi instalado. Rode instalar.bat com internet primeiro.
  pause
  exit /b 1
)
echo Abrindo o app em http://localhost:8501 ...  (feche esta janela para encerrar)
start "" cmd /c "timeout /t 5 >nul & start http://localhost:8501"
".venv\Scripts\python.exe" -m streamlit run app.py
pause
