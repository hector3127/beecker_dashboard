[CmdletBinding()]
param(
    [switch]$Install,
    [string]$ProjectDir = (Split-Path -Parent $PSScriptRoot),
    [string]$TaskName = 'Beecker-Dashboard-Nocturno'
)

$ErrorActionPreference = 'Stop'
$ProjectDir = (Resolve-Path -LiteralPath $ProjectDir).Path
$taskPython = Join-Path $ProjectDir '.venv\Scripts\python.exe'
$taskManage = Join-Path $ProjectDir 'manage.py'
if (-not (Test-Path -LiteralPath $taskPython)) {
    throw "No existe el Python del proyecto: $taskPython"
}
if (-not $Install) {
    Write-Host "[Vista previa] ${TaskName}: lunes a viernes, 23:00 (hora local)."
    Write-Host "Carpeta: $ProjectDir"
    Write-Host "Comando: $taskPython $taskManage sync_dashboard"
    Write-Host 'Usa -Install para registrar esta tarea. No se modificaron otras tareas.'
    return
}
$taskAction = New-ScheduledTaskAction -Execute $taskPython `
    -Argument "`"$taskManage`" sync_dashboard" -WorkingDirectory $ProjectDir
$taskTrigger = New-ScheduledTaskTrigger -Weekly -WeeksInterval 1 `
    -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At '23:00'
$taskSettings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew `
    -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 6)
Register-ScheduledTask -TaskName $TaskName -Action $taskAction `
    -Trigger $taskTrigger -Settings $taskSettings `
    -Description 'Actualiza fuentes generales y ROC y prepara las vistas una vez.' `
    -Force | Out-Null
Write-Host "Registrada ${TaskName}: lunes a viernes a las 23:00, hora local."
