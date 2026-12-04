# ReconLens Phase 4: create a NEW private repository and push this source tree.
# Run this script INSIDE the extracted ReconLens directory in PowerShell.
# No GitHub credentials are stored in this script.
param(
    [switch]$Public
)

$ErrorActionPreference = 'Stop'
$owner = 'varunsharma0909'
$repo = 'ReconLens-Phase4'
$fullRepo = "$owner/$repo"
$projectDir = $PSScriptRoot

function Require-Tool([string]$tool, [string]$hint) {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
        throw "Missing '$tool'. $hint"
    }
}

Require-Tool 'git' 'Install Git for Windows: https://git-scm.com/download/win'
Require-Tool 'gh' 'Install GitHub CLI using: winget install --id GitHub.cli --exact (then reopen PowerShell)'

# Checking a missing login is expected on first use; do not let native stderr terminate the script.
$originalErrorActionPreference = $ErrorActionPreference
try {
    $ErrorActionPreference = 'Continue'
    & gh auth status 1>$null 2>$null
    $authenticated = ($LASTEXITCODE -eq 0)
} finally {
    $ErrorActionPreference = $originalErrorActionPreference
}
if (-not $authenticated) {
    Write-Host 'Sign in to GitHub in the browser...' -ForegroundColor Yellow
    & gh auth login --web
    if ($LASTEXITCODE -ne 0) { throw 'GitHub login did not succeed.' }
}

$active = (& gh api user --jq .login).Trim()
if ($LASTEXITCODE -ne 0) { throw 'Could not identify the authenticated GitHub account.' }
if ($active -ne $owner) {
    throw "Authenticated as '$active', expected '$owner'. Use: gh auth switch --user $owner"
}

# gh repo view returns a 404 (stderr) for a NEW repo. In Windows PowerShell 5.1,
# that response becomes a terminating error when ErrorActionPreference is Stop.
# Instead, list the signed-in user's repositories; an empty match is normal.
$existingRepoNames = @(& gh repo list $owner --limit 1000 --json name --jq '.[].name')
if ($LASTEXITCODE -ne 0) { throw 'Could not check GitHub repositories. Run: gh auth status' }
if ($existingRepoNames -contains $repo) {
    throw "Repository $fullRepo already exists. Nothing was overwritten. If upload previously failed, use 'git push -u origin main' in the project directory."
}

if (-not (Test-Path (Join-Path $projectDir 'app.py')) -or -not (Test-Path (Join-Path $projectDir 'README.md'))) {
    throw 'Extract the ZIP and run this file inside its ReconLens folder (beside app.py and README.md).'
}
if (Test-Path (Join-Path $projectDir '.env')) {
    Write-Warning 'Local .env detected. It must NEVER be pushed. The checked-in .gitignore must exclude it.'
}

# Avoid probing a non-Git folder using a command that writes a routine fatal message to stderr.
if (Test-Path (Join-Path $projectDir '.git')) {
    $gitTop = (& git -C $projectDir rev-parse --show-toplevel)
    if ($LASTEXITCODE -ne 0) { throw 'Could not inspect the existing local Git repository.' }
    if ([System.IO.Path]::GetFullPath($gitTop).TrimEnd('\','/') -ne [System.IO.Path]::GetFullPath($projectDir).TrimEnd('\','/')) {
        throw 'The Git repository is not rooted in this ReconLens folder.'
    }
} else {
    $parent = Split-Path $projectDir -Parent
    while ($parent -and (Test-Path $parent)) {
        if (Test-Path (Join-Path $parent '.git')) {
            throw 'This folder is inside another Git repository. Extract it into a separate standalone folder.'
        }
        $next = Split-Path $parent -Parent
        if (-not $next -or $next -eq $parent) { break }
        $parent = $next
    }
    & git -C $projectDir init -b main
    if ($LASTEXITCODE -ne 0) { throw 'Could not initialize Git.' }
}

& git -C $projectDir add -A
if ($LASTEXITCODE -ne 0) { throw 'Could not stage files.' }

$staged = @(& git -C $projectDir diff --cached --name-only)
$unsafe = @($staged | Where-Object { $_ -match '(^|/)(\.env($|\.)|\.venv|venv|__pycache__|\.git|\.pytest_cache)(/|$)|\.(db|sqlite|sqlite3|pyc|pem|key|log)$' -and $_ -notmatch '^\.env\.example$' })
if ($unsafe.Count -gt 0) {
    & git -C $projectDir reset | Out-Null
    throw "Unsafe files were staged: $($unsafe -join ', '). They were unstaged; fix .gitignore before retrying."
}

& git -C $projectDir diff --cached --quiet
if ($LASTEXITCODE -ne 0) {
    & git -C $projectDir commit -m 'Initial release: ReconLens Phase 4'
    if ($LASTEXITCODE -ne 0) {
        throw 'Commit failed. Set Git identity with: git config --global user.name "Your Name" and git config --global user.email "you@example.com"'
    }
}

$visibility = if ($Public) { '--public' } else { '--private' }
Write-Host "Creating $fullRepo as $(if ($Public) { 'PUBLIC' } else { 'PRIVATE' }) and pushing Phase 4 files..." -ForegroundColor Cyan
& gh repo create $fullRepo $visibility --source $projectDir --remote origin --push
if ($LASTEXITCODE -ne 0) {
    throw "GitHub creation/push failed. Check https://github.com/$fullRepo and the error above before retrying."
}
Write-Host "Success: https://github.com/$fullRepo" -ForegroundColor Green
