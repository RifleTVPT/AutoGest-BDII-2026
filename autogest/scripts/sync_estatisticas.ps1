# Sincronização diária (06:00) PostgreSQL -> MongoDB (Aula 12)
# Agendamento Windows:
# schtasks /create /tn "AutoGest - Sincronizar estatisticas" /tr "powershell.exe -ExecutionPolicy Bypass -File C:\Users\Utilizador\Desktop\Informatica\3ano-semestre_1\BD2\BD2_AutoGest\autogest\scripts\sync_estatisticas.ps1" /sc daily /st 06:00 /ru SYSTEM /rl HIGHEST

$ProjectDir = Split-Path -Parent $PSScriptRoot
$RootDir = Split-Path -Parent $ProjectDir
$LogDir = Join-Path $ProjectDir "logs"

if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir | Out-Null
}

Set-Location $ProjectDir
& (Join-Path $RootDir "my_django_environment\Scripts\python.exe") manage.py popular_mongo *>> (Join-Path $LogDir "sync.log")
exit $LASTEXITCODE
