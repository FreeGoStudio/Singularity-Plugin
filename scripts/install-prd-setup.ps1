param([string]$CodexHome = $env:CODEX_HOME)
$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'install-skill.ps1') -SkillName prd-setup -CodexHome $CodexHome
