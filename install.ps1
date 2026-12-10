# thousand-eyes - Windows installer (PowerShell 5.1+). No admin rights, no system Python.
#
#   .\install.ps1
#
# Installs a private Python into %USERPROFILE%\.thousand-eyes\venv, the tool, and every
# optional arm the README advertises, then prints the exact command to run.
# A missing prerequisite prints ONE plain sentence - never a traceback.

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

function Say($msg, $colour = 'Gray') { Write-Host $msg -ForegroundColor $colour }
function Fail($msg) {
    Say ""
    Say "  $msg" 'Yellow'
    Say "  nothing was installed." 'DarkGray'
    exit 1
}

Say ""
Say "  ████ THOUSAND EYES ████" 'Magenta'
Say "  one seed in - your whole public footprint out" 'DarkGray'
Say ""

$HomeDir = if ($env:THOUSAND_EYES_HOME) { $env:THOUSAND_EYES_HOME } else { Join-Path $env:USERPROFILE '.thousand-eyes' }
$Venv = Join-Path $HomeDir 'venv'
$PyExe = Join-Path $Venv 'Scripts\python.exe'

function Test-Python($exe, $pyArgs) {
    # $pyArgs, not $args: $args is an automatic variable inside a PowerShell function
    try {
        & $exe $pyArgs -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' 2>$null | Out-Null
        return ($LASTEXITCODE -eq 0)
    } catch { return $false }
}

# ---- 1. find or install a Python 3.10+ (user-local, no admin) ----
$Python = $null
foreach ($cand in @(@{exe = 'py'; args = '-3'}, @{exe = 'python'; args = ''}, @{exe = 'python3'; args = ''})) {
    $cmd = Get-Command $cand.exe -ErrorAction SilentlyContinue
    if (-not $cmd) { continue }
    if (Test-Python $cand.exe $cand.args) { $Python = $cand; break }
}
if (-not $Python) {
    # A python.org per-user install already on disk (installed by someone else, not on PATH)
    $found = Get-ChildItem "$env:LOCALAPPDATA\Programs\Python" -Filter 'python.exe' -Recurse -ErrorAction SilentlyContinue |
             Where-Object { $_.FullName -match 'Python3(1[0-9]|[0-9])' } | Select-Object -First 1
    if ($found) { $Python = @{exe = $found.FullName; args = '' } }
}
if (-not $Python) {
    Say "  no Python 3.10+ found - installing a private copy for this user (no admin, no PATH changes to system Python)" 'DarkGray'
    $url = 'https://www.python.org/ftp/python/3.12.7/python-3.12.7-amd64.exe'
    $exe = Join-Path $env:TEMP 'te-python-setup.exe'
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        Invoke-WebRequest -Uri $url -OutFile $exe -UseBasicParsing
        Start-Process -FilePath $exe -Wait -ArgumentList '/quiet', 'InstallAllUsers=0', 'PrependPath=1', 'Include_launcher=1', 'Include_pip=1'
    } catch {
        Fail "could not download Python automatically. Install Python 3.10+ from https://www.python.org/downloads/ (tick 'Add python.exe to PATH'), then run this script again."
    }
    $found = Get-ChildItem "$env:LOCALAPPDATA\Programs\Python" -Filter 'python.exe' -Recurse -ErrorAction SilentlyContinue |
             Sort-Object FullName -Descending | Select-Object -First 1
    if (-not $found) { Fail "Python installed but python.exe was not found under $env:LOCALAPPDATA\Programs\Python. Install Python 3.10+ from https://www.python.org/downloads/ and run this again." }
    $Python = @{exe = $found.FullName; args = '' }
}
Say "  python: $($Python.exe) $($Python.args)" 'DarkGray'

# ---- 2. venv + the tool itself ----
New-Item -ItemType Directory -Force -Path $HomeDir | Out-Null
if (-not (Test-Path $PyExe)) {
    & $Python.exe $Python.args -m venv $Venv
    if ($LASTEXITCODE -ne 0) { Fail "could not create the virtual environment at $Venv." }
}
& $PyExe -m pip install --quiet --upgrade pip wheel 2>$null | Out-Null

& $PyExe -m pip install --quiet 'httpx[http2]>=0.27,<0.29' 'rich>=13,<16'
if ($LASTEXITCODE -ne 0) { Fail "could not install the core dependencies (httpx, rich). Check your internet connection and run this again." }

$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
if (Test-Path (Join-Path $Here 'pyproject.toml')) {
    Say "  installing thousand-eyes from this checkout" 'DarkGray'
    & $PyExe -m pip install --quiet --no-deps -e $Here
} else {
    Say "  installing thousand-eyes from github" 'DarkGray'
    & $PyExe -m pip install --quiet --no-deps 'git+https://github.com/harshaxyZ/thousand-eyes-osint.git'
    if ($LASTEXITCODE -ne 0) {
        Fail "could not install from git. Clone the repository first (git clone https://github.com/harshaxyZ/thousand-eyes-osint) and run .\install.ps1 from inside it."
    }
}

# ---- 3. optional arms: every one advertised as working, each reported ----
$Arms = @(
    @{ name = 'banner';       spec = 'numpy>=1.26,<3' },
    @{ name = 'phone';        spec = 'phonenumbers>=8' },
    @{ name = 'search';       spec = 'ddgs>=9' },
    @{ name = 'sherlock';     spec = 'sherlock-project>=0.16' },
    @{ name = 'maigret';      spec = 'maigret>=0.6' },
    @{ name = 'tor';          spec = 'socksio>=1.0,<2' },
    @{ name = 'user-scanner'; spec = 'user-scanner>=1.5' }
)
$State = @{}
foreach ($arm in $Arms) {
    & $PyExe -m pip install --quiet $arm.spec 2>$null | Out-Null
    $State[$arm.name] = if ($LASTEXITCODE -eq 0) { 'on' } else { 'MISSING' }
}

$Coverage = (& $PyExe -c "from thousand_eyes.modules import sherlock_sweep, maigret_sweep; sh=len([r for r in sherlock_sweep._load_rules() if r.get('url')]); mg=len([r for r in maigret_sweep._load_rules() if r.get('url')]); print('sherlock %d + maigret %d = %d verified username rules' % (sh, mg, sh+mg))" 2>$null)

Say ""
Say "  arms" 'White'
foreach ($arm in $Arms) { Say ("    {0,-13} {1}" -f $arm.name, $State[$arm.name]) 'Gray' }
if ($Coverage) { Say "    dataset      $Coverage" 'Gray' }

# ---- 4. a shim so the tool is callable by name ----
$Bin = Join-Path $HomeDir 'bin'
New-Item -ItemType Directory -Force -Path $Bin | Out-Null
$Shim = Join-Path $Bin 'thousand-eyes.cmd'
"@echo off`r`n`"$PyExe`" -m thousand_eyes.cli %*" | Set-Content -Path $Shim -Encoding ASCII

Say ""
Say "  installed" 'Green'
Say ""
Say "  next command:" 'White'
Say "    & `"$PyExe`" you@example.com" 'Cyan'
Say ""
Say "  (add --quick for a 45s run, --deep for 900s, --handle for a username, --dossier for the full report)" 'DarkGray'
Say "  (the shim $Shim works too - add $Bin to PATH to type 'thousand-eyes' anywhere)" 'DarkGray'
Say ""
