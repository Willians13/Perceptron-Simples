@echo off
REM Rode UMA VEZ, com internet. Cria o ambiente .venv dentro desta pasta
REM com tudo o que o projeto precisa. Depois disso, nada mais precisa de internet.
cd /d "%~dp0"
echo Criando o ambiente .venv ...
uv venv .venv
if errorlevel 1 goto erro
echo Instalando os pacotes ...
uv pip install --python .venv -r requirements.txt
if errorlevel 1 goto erro
echo.
echo Pronto! Agora use iniciar.bat (funciona sem internet).
pause
exit /b 0
:erro
echo.
echo Deu erro. Confira se esta com internet e se o uv esta instalado.
pause
exit /b 1
