
# StyleSense - Development Environment Setup
# Compatible with Windows PowerShell 5.1

[CmdletBinding()]
param(
    [switch]$RefreshDependencies,
    [switch]$CheckOnly
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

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

function Invoke-Checked {
    param(
        [string]$Executable,
        [string[]]$Arguments
    )

    & $Executable @Arguments

    if ($LASTEXITCODE -ne 0) {
        throw "Command failed with exit code $LASTEXITCODE`: $Executable"
    }
}

function Assert-Command {
    param([string]$Name)

    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Required command not found: $Name"
    }

    Write-Success "$Name is available"
}

function Initialize-EnvironmentFile {
    param(
        [string]$Template,
        [string]$Destination
    )

    if (Test-Path -LiteralPath $Destination) {
        Write-Success "Existing configuration preserved: $Destination"
        return
    }

    if (-not (Test-Path -LiteralPath $Template)) {
        throw "Environment template not found: $Template"
    }

    if ($CheckOnly) {
        Write-Notice "Configuration needs creation: $Destination"
        return
    }

    Copy-Item -LiteralPath $Template -Destination $Destination

    Write-Success "Created configuration: $Destination"
}

function Initialize-PythonService {
    param(
        [string]$ServiceName,
        [string]$Directory
    )

    Write-Section "$ServiceName environment"

    $ServicePath = Join-Path $Root $Directory
    $VenvPath = Join-Path $ServicePath ".venv"
    $Python = Join-Path $VenvPath "Scripts\python.exe"
    $Requirements = Join-Path $ServicePath "requirements.txt"

    if (-not (Test-Path -LiteralPath $Requirements)) {
        throw "Requirements file missing: $Requirements"
    }

    $Created = $false

    if (-not (Test-Path -LiteralPath $Python)) {

        if ($CheckOnly) {
            Write-Notice "$ServiceName virtual environment is missing"
            return
        }

        Write-Notice "Creating $ServiceName virtual environment"

        Invoke-Checked -Executable "py" -Arguments @(
            "-3.14", "-m", "venv", $VenvPath
        )

        $Created = $true
    }
    else {
        Write-Success "Existing virtual environment found"
    }

    Invoke-Checked -Executable $Python -Arguments @(
        "--version"
    )

    if ($CheckOnly) {
        Write-Notice "Dependency installation skipped"
    }
    elseif ($Created -or $RefreshDependencies) {

        Write-Notice "Installing requirements for $ServiceName"

        Invoke-Checked -Executable $Python -Arguments @(
            "-m", "pip", "install", "-r", $Requirements
        )
    }
    else {
        Write-Notice "Reusing existing dependencies"
    }

    Invoke-Checked -Executable $Python -Arguments @(
        "-m", "pip", "check"
    )

    $CheckRequirements = @'
import importlib.metadata as metadata
import sys
from pathlib import Path
from pip._vendor.packaging.requirements import Requirement

errors = []

for line in Path(sys.argv[1]).read_text(encoding="utf-8-sig").splitlines():
    line = line.strip()

    if not line or line.startswith("#"):
        continue

    requirement = Requirement(line)

    if requirement.marker and not requirement.marker.evaluate():
        continue

    try:
        installed = metadata.version(requirement.name)

        if not requirement.specifier.contains(
            installed, prereleases=True
        ):
            errors.append(
                f"{requirement.name}: installed {installed}, "
                f"required {requirement.specifier}"
            )

    except metadata.PackageNotFoundError:
        errors.append(f"{requirement.name}: missing")

if errors:
    for error in errors:
        print(error)
    sys.exit(1)

print("Declared requirements satisfied")
'@

    $CheckRequirements | & $Python - $Requirements

if ($LASTEXITCODE -ne 0) {
    throw "Dependency verification failed for $ServiceName"
}

    Write-Success "$ServiceName dependency checks passed"
}

function Initialize-Frontend {

    Write-Section "Frontend environment"

    $FrontendPath = Join-Path $Root "frontend"
    $NodeModules = Join-Path $FrontendPath "node_modules"
    $LockFile = Join-Path $FrontendPath "package-lock.json"

    if (-not (Test-Path -LiteralPath $LockFile)) {
        throw "Frontend package-lock.json is missing"
    }

    Push-Location $FrontendPath

    try {

        if ($CheckOnly) {
            if (Test-Path -LiteralPath $NodeModules) {
                Write-Success "Frontend dependencies exist"
            }
            else {
                Write-Notice "Frontend dependencies are missing"
                return
            }
        }
        elseif (
            (-not (Test-Path -LiteralPath $NodeModules)) -or
            $RefreshDependencies
        ) {

            Write-Notice "Installing frontend dependencies"

            Invoke-Checked -Executable "npm.cmd" -Arguments @(
                "ci"
            )
        }
        else {
            Write-Success "Reusing frontend dependencies"
        }

        Invoke-Checked -Executable "npm.cmd" -Arguments @(
            "ls", "--depth=0"
        )

        Write-Success "Frontend dependency checks passed"
    }
    finally {
        Pop-Location
    }
}

try {

    Write-Section "StyleSense development setup"

    Write-Host "Repository: $Root"

    if ($CheckOnly) {
        Write-Notice "Check-only mode: no installation or configuration changes"
    }

    Write-Section "Required tools"

    Assert-Command "git"
    Assert-Command "py"
    Assert-Command "node"
    Assert-Command "npm.cmd"

    Invoke-Checked -Executable "py" -Arguments @(
        "-3.14", "--version"
    )

    Invoke-Checked -Executable "node" -Arguments @(
        "--version"
    )

    Invoke-Checked -Executable "npm.cmd" -Arguments @(
        "--version"
    )

    Write-Section "Environment configuration"

    Initialize-EnvironmentFile `
        -Template (Join-Path $Root "backend\.env.example") `
        -Destination (Join-Path $Root "backend\.env")

    Initialize-EnvironmentFile `
        -Template (Join-Path $Root "ai-service\.env.example") `
        -Destination (Join-Path $Root "ai-service\.env")

    Initialize-EnvironmentFile `
        -Template (Join-Path $Root "frontend\.env.example") `
        -Destination (Join-Path $Root "frontend\.env.local")

    Initialize-PythonService `
        -ServiceName "Backend" `
        -Directory "backend"

    Initialize-PythonService `
        -ServiceName "Mock API" `
        -Directory "mock-api"

    Initialize-PythonService `
        -ServiceName "AI Service" `
        -Directory "ai-service"

    Initialize-Frontend

    Write-Section "Setup summary"

    if ($CheckOnly) {
        Write-Success "Read-only inspection completed"
        Write-Notice "Review any missing-environment notices above"
    }
    else {
        Write-Success "Development dependency setup completed"
    }

    Write-Notice "AI credentials must be configured manually"
    Write-Notice "Frontend API URL must match the selected development mode"
    Write-Notice "Database migrations and seeding are not performed automatically"
    Write-Notice "No application servers were started"
    Write-Notice "No GroqCloud requests were made"

    exit 0
}
catch {

    Write-Host "`n[FAIL] $($_.Exception.Message)" `
        -ForegroundColor Red

    exit 1
}
