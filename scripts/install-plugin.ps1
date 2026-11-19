param([ValidateSet('requirements','development')][string[]]$Plugin = @('requirements','development'))
$ErrorActionPreference = 'Stop'
$repoRoot = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
$codex = (Get-Command codex -ErrorAction Stop).Source
Get-Command uv -ErrorAction Stop | Out-Null
$bundleOutput = & python (Join-Path $repoRoot 'scripts/build-plugins.py')
if ($LASTEXITCODE -ne 0) { throw 'Plugin bundle build failed.' }
$bundleRoot = ($bundleOutput | Select-Object -Last 1).Trim()
& $codex plugin marketplace add $repoRoot --json
if ($LASTEXITCODE -ne 0) { throw 'Codex marketplace registration failed.' }
$beforeJson = & $codex plugin list --marketplace singularity-local --json
if ($LASTEXITCODE -ne 0) { throw 'Cannot read installed plugin state.' }
$before = ($beforeJson -join "`n") | ConvertFrom-Json
foreach ($key in $Plugin) {
  $desired = Get-Content -LiteralPath (Join-Path $bundleRoot "$key/.codex-plugin/plugin.json") -Raw | ConvertFrom-Json
  $same = @($before.installed | Where-Object { $_.pluginId -eq "singularity-$key@singularity-local" -and $_.version -eq $desired.version -and $_.installed -and $_.enabled })
  if ($same.Count -eq 1) { continue }
  & $codex plugin add "singularity-$key@singularity-local" --json
  if ($LASTEXITCODE -ne 0) { throw "Codex installation failed: $key" }
}
$statusJson = & $codex plugin list --marketplace singularity-local --json
if ($LASTEXITCODE -ne 0) { throw 'Codex plugin status query failed.' }
$status = ($statusJson -join "`n") | ConvertFrom-Json
foreach ($key in $Plugin) {
  $manifest = Get-Content -LiteralPath (Join-Path $bundleRoot "$key/.codex-plugin/plugin.json") -Raw | ConvertFrom-Json
  $installed = @($status.installed | Where-Object { $_.pluginId -eq "singularity-$key@singularity-local" -and $_.version -eq $manifest.version -and $_.installed -and $_.enabled })
  if ($installed.Count -ne 1) { throw "Installed plugin/version mismatch: $key" }
}
& uv run --script (Join-Path $repoRoot 'scripts/install-shared-runtime.py') --bundle $bundleRoot
if ($LASTEXITCODE -ne 0) { throw 'Shared runtime registration failed.' }
& $codex plugin list --marketplace singularity-local --json
if ($LASTEXITCODE -ne 0) { throw 'Final plugin status query failed.' }
