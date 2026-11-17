param(
  [ValidateSet('prd', 'prd-setup', 'prototype-publish')]
  [string[]]$SkillName = @('prd', 'prd-setup', 'prototype-publish'),
  [string]$CodexHome = $env:CODEX_HOME
)
$ErrorActionPreference = 'Stop'
$repoRoot = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
if ([string]::IsNullOrWhiteSpace($CodexHome)) { $CodexHome = Join-Path $env:USERPROFILE '.codex' }
$skillsRoot = [IO.Path]::GetFullPath((Join-Path $CodexHome 'skills'))
if ($skillsRoot.Equals($repoRoot, [StringComparison]::OrdinalIgnoreCase) -or
    $skillsRoot.StartsWith($repoRoot + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
  throw 'Install destination must be outside the plugin source repository.'
}
# The three entrypoints reference each other and are delivered as one local bundle.
$selected = @('prd', 'prd-setup', 'prototype-publish')
foreach ($name in $selected) {
  if (-not (Test-Path -LiteralPath (Join-Path $repoRoot "skills/$name/SKILL.md") -PathType Leaf)) {
    throw "Missing bundled skill: $name"
  }
}
New-Item -ItemType Directory -Force -Path $skillsRoot | Out-Null
foreach ($name in $selected) {
  $target = [IO.Path]::GetFullPath((Join-Path $skillsRoot $name))
  if ((Split-Path -Parent $target) -ne $skillsRoot) { throw 'Invalid install target.' }
  if (Test-Path -LiteralPath $target) {
    $item = Get-Item -LiteralPath $target -Force
    if (-not $item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
      throw "Target must be an ordinary skill directory: $target"
    }
  }
  $suffix = [Guid]::NewGuid().ToString('N')
  $staged = Join-Path $skillsRoot ".$name.install-$suffix"
  Copy-Item -LiteralPath (Join-Path $repoRoot "skills/$name") -Destination $staged -Recurse
  if (-not (Test-Path -LiteralPath (Join-Path $staged 'SKILL.md') -PathType Leaf)) { throw 'Staging failed.' }
  $backup = $null
  if (Test-Path -LiteralPath $target) {
    $backup = Join-Path $skillsRoot "$name.backup-$(Get-Date -Format yyyyMMdd-HHmmss)-$suffix"
    # Both checked paths are direct children of the selected skills root.
    Move-Item -LiteralPath $target -Destination $backup
  }
  try { Move-Item -LiteralPath $staged -Destination $target }
  catch {
    if ($backup -and -not (Test-Path -LiteralPath $target)) { Move-Item -LiteralPath $backup -Destination $target }
    throw
  }
  [pscustomobject]@{ skill = $name; target = $target; backup = $backup }
}
