@echo off
setlocal
cd /d "%~dp0"
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -Command "try { $r=Invoke-RestMethod 'http://127.0.0.1:8766/api/bootstrap' -TimeoutSec 2; if($r.modelo_disponivel -ne $null){Start-Process 'http://127.0.0.1:8766/';exit 0};exit 1 } catch {exit 1}"
if not errorlevel 1 exit /b 0
if not exist "backend\.venv-fob\Scripts\python.exe" (
 echo Python local nao encontrado em backend\.venv-fob\Scripts\python.exe
 pause
 exit /b 1
)
set "PYTHONPATH=%~dp0backend"
"backend\.venv-fob\Scripts\python.exe" -B -m geracao_local.server
if errorlevel 1 (
 echo Nao foi possivel iniciar. Verifique se o gerador local ja esta aberto na porta 8766.
 pause
)
