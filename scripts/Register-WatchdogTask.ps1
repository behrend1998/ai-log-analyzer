<#
.SYNOPSIS
    Registriert den autonomen ai-log-analyzer Watchdog als tägliche Windows-Aufgabe (Task Scheduler).
.DESCRIPTION
    Erstellt einen Scheduled Task für den aktuellen Benutzer, der täglich zur gewünschten Uhrzeit
    die Report-Ordner von ps-client-diagnostics und ps-nis2-endpoint-audit prüft und bei
    Auffälligkeiten (WARN/CRIT/FAIL) automatisch eine lokale Offline-KI-Analyse erstellt.
.PARAMETER TaskName
    Name der geplanten Windows-Aufgabe (Standard: AI-Log-Analyzer-Watchdog).
.PARAMETER DailyTime
    Tägliche Ausführungszeit im Format HH:mm (Standard: 08:00).
.PARAMETER Model
    Zu verwendendes Ollama-Modell (Standard: qwen2.5:7b).
.EXAMPLE
    .\scripts\Register-WatchdogTask.ps1 -WhatIf
.EXAMPLE
    .\scripts\Register-WatchdogTask.ps1 -DailyTime '08:00' -Model 'qwen2.5:7b'
#>

[CmdletBinding(SupportsShouldProcess = $true)]
param (
    [Parameter()]
    [string]$TaskName = 'AI-Log-Analyzer-Watchdog',

    [Parameter()]
    [string]$DailyTime = '08:00',

    [Parameter()]
    [string]$Model = 'qwen2.5:7b'
)

$ErrorActionPreference = 'Stop'

try {
    $scriptRoot = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Path }
    $repoRoot = [System.IO.Path]::GetFullPath((Join-Path -Path $scriptRoot -ChildPath '..'))
    $scratchRoot = Split-Path -Path $repoRoot -Parent

    $watchdogPy = Join-Path -Path $repoRoot -ChildPath 'src\watchdog.py'
    $diagReports = Join-Path -Path $scratchRoot -ChildPath 'ps-client-diagnostics\reports'
    $nis2Reports = Join-Path -Path $scratchRoot -ChildPath 'ps-nis2-endpoint-audit\reports'

    $pythonExe = (Get-Command python -ErrorAction Stop).Source
    $argString = "`"$watchdogPy`" --watch-dir `"$diagReports`" --watch-dir `"$nis2Reports`" --provider ollama --model $Model"

    if ($PSCmdlet.ShouldProcess($TaskName, "Geplante Aufgabe täglich um $DailyTime registrieren")) {
        $action = New-ScheduledTaskAction -Execute $pythonExe -Argument $argString -WorkingDirectory $repoRoot
        $trigger = New-ScheduledTaskTrigger -Daily -At $DailyTime
        $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries

        $regParams = @{
            TaskName    = $TaskName
            Action      = $action
            Trigger     = $trigger
            Settings    = $settings
            Description = 'Autonomer Exception-Based IT-Watchdog (ai-log-analyzer + Ollama)'
            Force       = $true
        }
        Register-ScheduledTask @regParams | Out-Null
        Write-Host "[OK] Windows-Aufgabe '$TaskName' erfolgreich registriert (täglich um $DailyTime)." -ForegroundColor Green
    }
}
catch {
    Write-Error "Fehler beim Registrieren der Windows-Aufgabe: $($_.Exception.Message)"
    exit 1
}
