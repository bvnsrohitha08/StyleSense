
# StyleSense - Automated Development Startup
# Compatible with Windows PowerShell 5.1

[CmdletBinding()]
param(
    [ValidateSet("Mock", "Real", "All")]
    [string]$Mode = "Mock",

    [ValidateSet("Mock", "Real")]
    [string]$FrontendTarget = "Mock",

    [ValidateRange(10, 180)]
    [int]$TimeoutSeconds = 60
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$RuntimePath = Join-Path $Root "logs\development"
$StatePath = Join-Path $RuntimePath "services.json"

$Started = @()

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

function Get-PortListeners {
    param([int]$Port)

    Get-NetTCPConnection -State Listen -ErrorAction Stop |
        Where-Object { $_.LocalPort -eq $Port }
}

function Assert-FreePort {
    param([int]$Port)

    $Listeners = @(Get-PortListeners -Port $Port)

    if ($Listeners.Count -gt 0) {
        $Owners = ($Listeners.OwningProcess |
            Sort-Object -Unique) -join ", "

        throw "Port $Port is occupied by PID(s): $Owners"
    }

    Write-Success "Port $Port is available"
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

function Save-State {

    $State = [ordered]@{
        Version = 1
        Repository = $Root
        Mode = $Mode
        FrontendTarget = $FrontendTarget
        Services = @($Started)
    }

    $TemporaryPath = "$StatePath.tmp"

    $State |
        ConvertTo-Json -Depth 8 |
        Set-Content -LiteralPath $TemporaryPath -Encoding UTF8

    Move-Item `
        -LiteralPath $TemporaryPath `
        -Destination $StatePath `
        -Force
}

function Wait-Service {
    param($Service, $Record)

    $Deadline = (Get-Date).AddSeconds($TimeoutSeconds)

    while ((Get-Date) -lt $Deadline) {

        if (-not (Test-ProcessIdentity -Record $Record)) {
            throw "$($Service.Name) exited during startup. Check its logs."
        }

        try {
            $Response = Invoke-WebRequest `
                -Uri $Service.HealthUrl `
                -UseBasicParsing `
                -TimeoutSec 3

            if ($Response.StatusCode -eq 200) {
                Write-Success "$($Service.Name) is responding"
                return
            }
        }
        catch {
            # Service may still be initializing.
        }

        Start-Sleep -Seconds 1
    }

    throw "$($Service.Name) health check timed out."
}

function Start-ManagedService {
    param($Service)

    Write-Section "Starting $($Service.Name)"

    Assert-FreePort -Port $Service.Port

    $OutputLog = Join-Path $RuntimePath "$($Service.Key).stdout.log"
    $ErrorLog = Join-Path $RuntimePath "$($Service.Key).stderr.log"

    $Process = Start-Process `
        -FilePath $Service.Executable `
        -ArgumentList $Service.Arguments `
        -WorkingDirectory $Service.Directory `
        -RedirectStandardOutput $OutputLog `
        -RedirectStandardError $ErrorLog `
        -WindowStyle Hidden `
        -PassThru

    $Record = [PSCustomObject]@{
        Name = $Service.Name
        Key = $Service.Key
        Port = $Service.Port
        ProcessId = $Process.Id
        StartTicks = $Process.StartTime.ToUniversalTime().Ticks.ToString()
        HealthUrl = $Service.HealthUrl
        OutputLog = $OutputLog
        ErrorLog = $ErrorLog
    }

    $script:Started += $Record

    Save-State

    Write-Notice "Started PID $($Process.Id)"

    Wait-Service -Service $Service -Record $Record
}

function Stop-NewServices {

    $Remaining = @()

    for ($i = $Started.Count - 1; $i -ge 0; $i--) {

        $Record = $Started[$i]

        if (Test-ProcessIdentity -Record $Record) {

            Write-Notice "Cleaning up $($Record.Name)"

            & taskkill.exe /PID $Record.ProcessId /T /F |
                Out-Null

            if ($LASTEXITCODE -ne 0) {
                $Remaining += $Record
            }
        }
    }

    $script:Started = @($Remaining)

    if ($Started.Count -eq 0) {

        if (Test-Path -LiteralPath $StatePath) {
            Remove-Item -LiteralPath $StatePath -Force
        }
    }
    else {
        Save-State
        Write-Warning "Some processes require manual cleanup."
    }
}

$OldApiUrl = [Environment]::GetEnvironmentVariable(
    "VITE_API_BASE_URL", "Process"
)

$OldMockFlag = [Environment]::GetEnvironmentVariable(
    "VITE_ENABLE_DEV_AUTH_MOCK", "Process"
)

try {

    Write-Section "StyleSense development startup"

    if ($Mode -eq "Mock") {
        $FrontendTarget = "Mock"
    }
    elseif ($Mode -eq "Real") {
        $FrontendTarget = "Real"
    }

    Write-Host "Mode: $Mode"
    Write-Host "Frontend target: $FrontendTarget"

    if (Test-Path -LiteralPath $StatePath) {

        throw (
            "An existing service state file was found. " +
            "Do not start duplicate services. " +
            "Inspect: $StatePath"
        )
    }

    $Services = @()

    if ($Mode -in @("Real", "All")) {

        $Services += @{
            Name = "Real Backend"
            Key = "backend"
            Port = 8000
            Directory = Join-Path $Root "backend"
            Executable = Join-Path $Root "backend\.venv\Scripts\python.exe"
            Arguments = "-m uvicorn app.main:app --host 127.0.0.1 --port 8000"
            HealthUrl = "http://127.0.0.1:8000/health"
        }
    }

    if ($Mode -in @("Mock", "All")) {

        $Services += @{
            Name = "Mock API"
            Key = "mock-api"
            Port = 8001
            Directory = Join-Path $Root "mock-api"
            Executable = Join-Path $Root "mock-api\.venv\Scripts\python.exe"
            Arguments = "-m uvicorn main:app --host 127.0.0.1 --port 8001"
            HealthUrl = "http://127.0.0.1:8001/health"
        }
    }

    if ($Mode -in @("Real", "All")) {

        $Services += @{
            Name = "AI Service"
            Key = "ai-service"
            Port = 8002
            Directory = Join-Path $Root "ai-service"
            Executable = Join-Path $Root "ai-service\.venv\Scripts\python.exe"
            Arguments = "-m uvicorn app.main:app --host 127.0.0.1 --port 8002"
            HealthUrl = "http://127.0.0.1:8002/health"
        }
    }

    $Node = (Get-Command node.exe -ErrorAction Stop).Source

    $Vite = Join-Path $Root "frontend\node_modules\vite\bin\vite.js"

    if (-not (Test-Path -LiteralPath $Vite)) {
        throw "Vite is missing. Run scripts/setup.ps1 first."
    }

    $Services += @{
        Name = "Frontend"
        Key = "frontend"
        Port = 5173
        Directory = Join-Path $Root "frontend"
        Executable = $Node
        Arguments = "`"$Vite`" --host 127.0.0.1 --port 5173 --strictPort"
        HealthUrl = "http://127.0.0.1:5173/"
    }

    Write-Section "Preflight checks"

    foreach ($Service in $Services) {

        if (-not (Test-Path -LiteralPath $Service.Executable)) {
            throw "$($Service.Name) executable missing. Run setup.ps1."
        }

        Assert-FreePort -Port $Service.Port

        Write-Success "$($Service.Name) executable available"
    }

    if ($Mode -in @("Real", "All")) {

        foreach ($Directory in @("backend", "ai-service")) {

            $EnvironmentFile = Join-Path $Root "$Directory\.env"

            if (-not (Test-Path -LiteralPath $EnvironmentFile)) {
                throw "$Directory configuration is missing."
            }
        }

        Write-Notice "AI credential validity is not tested during startup."
    }

    New-Item `
        -ItemType Directory `
        -Path $RuntimePath `
        -Force |
        Out-Null

    Write-Section "Frontend configuration"

    if ($FrontendTarget -eq "Mock") {
        $env:VITE_API_BASE_URL = "http://127.0.0.1:8001/api"
    }
    else {
        $env:VITE_API_BASE_URL = "http://127.0.0.1:8000/api/v1"

        Write-Warning (
            "Real backend integration is incomplete. " +
            "Some frontend features may not work."
        )
    }

    $env:VITE_ENABLE_DEV_AUTH_MOCK = "false"

    Write-Host "API URL: $env:VITE_API_BASE_URL"

    foreach ($Service in $Services) {
        Start-ManagedService -Service $Service
    }

    Write-Section "Startup summary"

    $Started |
        Select-Object Name, Port, ProcessId, HealthUrl |
        Format-Table -AutoSize

    Write-Success "Selected development services started"

    Write-Host "Frontend: http://127.0.0.1:5173"
    Write-Host "Logs: $RuntimePath"
    Write-Host "Process state: $StatePath"

    Write-Notice "No environment files were overwritten."
    Write-Notice "No database migrations or seeding were performed."
    Write-Notice "No GroqCloud generation requests were made."

    exit 0
}
catch {

    Write-Host "`n[FAIL] $($_.Exception.Message)" `
        -ForegroundColor Red

    if ($Started.Count -gt 0) {
        Stop-NewServices
    }

    exit 1
}
finally {

    [Environment]::SetEnvironmentVariable(
        "VITE_API_BASE_URL", $OldApiUrl, "Process"
    )

    [Environment]::SetEnvironmentVariable(
        "VITE_ENABLE_DEV_AUTH_MOCK", $OldMockFlag, "Process"
    )
}
