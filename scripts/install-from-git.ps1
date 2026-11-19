param(
  [Parameter(Mandatory = $true)][string]$RepoUrl,
  [Parameter(Mandatory = $true)][string]$Branch,
  [string]$CodexHome = $env:CODEX_HOME,
  [string]$InstallRoot = (Join-Path $env:TEMP 'Singularity-Plugin-install'),
  [ValidateSet('requirements', 'development')][string[]]$Plugin = @('requirements', 'development')
)
$ErrorActionPreference = 'Stop'
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw 'Git is required.' }
# A fresh checkout avoids resetting or deleting an existing user's worktree.
$repoDir = Join-Path ([IO.Path]::GetFullPath($InstallRoot)) ('repo-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $repoDir) | Out-Null
& git clone --depth 1 --branch $Branch -- $RepoUrl $repoDir
if ($LASTEXITCODE -ne 0) { throw "Git clone failed (exit $LASTEXITCODE)." }
$installer = Join-Path $repoDir 'scripts/install-plugin.ps1'
if (-not (Test-Path -LiteralPath $installer -PathType Leaf)) { throw 'Selected revision has no skill installer.' }
if ($CodexHome) { $env:CODEX_HOME = $CodexHome }
& $installer -Plugin $Plugin
Write-Host "Source checkout retained at: $repoDir"
