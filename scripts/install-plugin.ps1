param()
$ErrorActionPreference = 'Stop'
$repoRoot = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
$codex = (Get-Command codex -ErrorAction Stop).Source
Get-Command uv -ErrorAction Stop | Out-Null
foreach ($relative in @('.codex-plugin/plugin.json', '.mcp.json', 'scripts/plane_mcp.py', 'scripts/prototype_mcp.py', '.agents/plugins/marketplace.json', 'skills/prd/SKILL.md', 'skills/prototype-publish/SKILL.md')) {
  if (-not (Test-Path -LiteralPath (Join-Path $repoRoot $relative) -PathType Leaf)) {
    throw "Missing plugin file: $relative"
  }
}
& $codex plugin marketplace add $repoRoot --json
if ($LASTEXITCODE -ne 0) { throw 'Codex marketplace registration failed.' }
& $codex plugin add 'singularity@singularity-local' --json
if ($LASTEXITCODE -ne 0) { throw 'Codex plugin installation failed.' }
$statusJson = & $codex plugin list --marketplace singularity-local --json
if ($LASTEXITCODE -ne 0) { throw 'Codex plugin status query failed.' }
$status = ($statusJson -join "`n") | ConvertFrom-Json
$installed = @($status.installed | Where-Object { $_.pluginId -eq 'singularity@singularity-local' -and $_.installed -and $_.enabled })
if ($installed.Count -ne 1) { throw 'Singularity plugin is not installed and enabled.' }
$statusJson
