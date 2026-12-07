
# StyleSense - Automated Development Shutdown
# Compatible with Windows PowerShell 5.1

[CmdletBinding()]
param(
    [switch]$CheckOnly
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$RuntimePath = Join-Path $Root "logs\development"
$StatePath = Join-Path $RuntimePath "services.json"

function Write-Section {
    param([string]$Message)
    Write-Host "`n===== $Message =====" -ForegroundColor Cyan
}

function Write-Success {
    param([string]$Message)
    Write-Host "[PASS] $Message" -ForegroundColor Green
}

function Write-Notice {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Yellow
}

function Test-ProcessIdentity {
    param($Record)

    $Process = Get-Process `
        -Id ([int]$Record.ProcessId) `
        -ErrorAction SilentlyContinue

    if (-not $Process) {
        return $false
    }

    try {
        return (
            $Process.StartTime.ToUniversalTime().Ticks.ToString() `
                -eq [string]$Record.StartTicks
        )
    }
    catch {
        return $false
    }
}

function Get-PortListeners {
    param([int]$Port)

    Get-NetTCPConnection -State Listen -ErrorAction Stop |
        Where-Object { $_.LocalPort -eq $Port }
}

function Save-RemainingState {
    param($State, [array]$Remaining)

    $State.Services = @($Remaining)

    $TemporaryPath = "$StatePath.tmp"

    $State |
        ConvertTo-Json -Depth 8 |
        Set-Content -LiteralPath $TemporaryPath -Encoding UTF8

    Move-Item `
        -LiteralPath $TemporaryPath `
        -Destination $StatePath `
        -Force
}

try {

    Write-Section "StyleSense development shutdown"

    if (-not (Test-Path -LiteralPath $StatePath)) {

        Write-Notice "No managed service state file found."
        Write-Notice "No processes were terminated."

        exit 0
    }

    $State = Get-Content `
        -LiteralPath $StatePath `
        -Raw |
        ConvertFrom-Json

    if ($State.Version -ne 1) {
        throw "Unsupported service state version."
    }

    if ($State.Repository -ne $Root) {
        throw "Service state belongs to another repository."
    }

    $Services = @($State.Services)

    $AllowedPorts = @{
        "backend" = 8000
        "mock-api" = 8001
        "ai-service" = 8002
        "frontend" = 5173
    }

    foreach ($Record in $Services) {

        if (-not $AllowedPorts.ContainsKey(
            [string]$Record.Key
        )) {
            throw "Unknown service in runtime state."
        }

        if (
            [int]$Record.Port -ne
            $AllowedPorts[[string]$Record.Key]
        ) {
            throw "Unexpected port in runtime state."
        }

        if ([int]$Record.ProcessId -le 0) {
            throw "Invalid process ID in runtime state."
        }
    }

    Write-Host "Recorded mode: $($State.Mode)"
    Write-Host "Managed services: $($Services.Count)"

    if ($CheckOnly) {

        Write-Section "Read-only shutdown inspection"

        foreach ($Record in $Services) {

            $IdentityMatches = Test-ProcessIdentity `
                -Record $Record

            $Listeners = @(
                Get-PortListeners -Port $Record.Port
            )

            [PSCustomObject]@{
                Service = $Record.Name
                Port = $Record.Port
                ProcessId = $Record.ProcessId
                IdentityMatches = $IdentityMatches
                PortListening = ($Listeners.Count -gt 0)
                ListenerPids = (
                    $Listeners.OwningProcess -join ", "
                )
            } | Format-List
        }

        Write-Notice "Check-only mode: no processes stopped."
        Write-Notice "Runtime state was not modified."

        exit 0
    }

    $Remaining = @()

    for ($i = $Services.Count - 1; $i -ge 0; $i--) {

        $Record = $Services[$i]

        Write-Section "Stopping $($Record.Name)"

        if (-not (Test-ProcessIdentity -Record $Record)) {

            Write-Notice "Recorded process is absent or identity changed."
            Write-Notice "No termination attempted."

            $Listeners = @(
                Get-PortListeners -Port $Record.Port
            )

            if ($Listeners.Count -gt 0) {

                Write-Warning "Port $($Record.Port) remains occupied."
                $Remaining += $Record
            }

            continue
        }

        Write-Notice "Stopping managed PID $($Record.ProcessId)"

        & taskkill.exe /PID $Record.ProcessId /T /F

        $KillExitCode = $LASTEXITCODE

        $Deadline = (Get-Date).AddSeconds(10)

        do {

            Start-Sleep -Milliseconds 500

            $StillRunning = Test-ProcessIdentity `
                -Record $Record

            $Listeners = @(
                Get-PortListeners -Port $Record.Port
            )

        } while (
            ($StillRunning -or $Listeners.Count -gt 0) -and
            (Get-Date) -lt $Deadline
        )

        if (
            $StillRunning -or
            $Listeners.Count -gt 0
        ) {

            Write-Warning (
                "$($Record.Name) requires manual inspection. " +
                "Taskkill exit code: $KillExitCode"
            )

            $Remaining += $Record
        }
        else {
            Write-Success "$($Record.Name) stopped"
        }
    }

    Write-Section "Shutdown summary"

    if ($Remaining.Count -eq 0) {

        Remove-Item `
            -LiteralPath $StatePath `
            -Force

        Write-Success "All recorded services cleared"
        Write-Success "Runtime state file removed"
        Write-Success "Diagnostic logs preserved"

        exit 0
    }

    Save-RemainingState `
        -State $State `
        -Remaining $Remaining

    Write-Warning "Some services require manual inspection."
    Write-Notice "Remaining process records were preserved."

    exit 1
}
catch {

    Write-Host "`n[FAIL] $($_.Exception.Message)" `
        -ForegroundColor Red

    exit 1
}
