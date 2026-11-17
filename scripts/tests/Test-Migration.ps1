$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$testRoot = Join-Path ([IO.Path]::GetTempPath()) ('singularity-migration-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $testRoot | Out-Null
function Assert($condition, [string]$message) { if (-not $condition) { throw $message } }
function Expect-Failure([scriptblock]$action, [string]$message) {
  $failed = $false
  try { & $action | Out-Null } catch { $failed = $true }
  Assert $failed $message
}
$installer = Join-Path $repoRoot 'scripts/install-skill.ps1'
$installHome = Join-Path $testRoot 'codex'
$first = @(& $installer -SkillName prd -CodexHome $installHome)
Assert ($first.Count -eq 2) 'Dependency bundle was not installed.'
Assert (-not (Test-Path "$installHome/skills/prd-setup")) 'Retired setup skill must not be installed.'
Expect-Failure { & $installer -SkillName 'prd-setup' -CodexHome $installHome } 'Retired setup skill must not be accepted.'
foreach ($name in @('prd','prototype-publish')) {
  Assert (Test-Path "$installHome/skills/$name/SKILL.md") "Missing installed $name"
}
Set-Content "$installHome/skills/prd/user-marker.txt" 'preserve old version'
New-Item -ItemType Directory -Path "$installHome/skills/unrelated" | Out-Null
Set-Content "$installHome/skills/unrelated/marker.txt" 'untouched'
$second = @(& $installer -SkillName prototype-publish -CodexHome $installHome)
$backup = ($second | Where-Object skill -eq 'prd').backup
Assert (Test-Path "$backup/user-marker.txt") 'Existing version was not backed up.'
Assert (-not (Test-Path "$installHome/skills/prd/user-marker.txt")) 'New install retained stale file.'
Assert ((Get-Content "$installHome/skills/unrelated/marker.txt") -eq 'untouched') 'Unrelated skill changed.'
Expect-Failure { & $installer -SkillName '../escape' -CodexHome $installHome } 'Invalid skill name accepted.'
Expect-Failure { & $installer -CodexHome $repoRoot } 'Source-overlapping target accepted.'

$workspace = Join-Path $testRoot 'workspace'
New-Item -ItemType Directory -Path "$workspace/Knowledge/manifests/POS", "$workspace/Knowledge/screenshot/POS" -Force | Out-Null
$scripts = Join-Path $repoRoot 'skills/prd/scripts'
$missing = (& "$scripts/Resolve-KnowledgeBase.ps1" -ProductId POS -WorkspaceRoot $workspace | ConvertFrom-Json)
Assert ($missing.status -eq 'blocked') 'Missing manifest must not be reported available.'
Add-Type -AssemblyName System.Drawing
$bitmap = [Drawing.Bitmap]::new(20, 10)
try { $bitmap.Save("$workspace/Knowledge/screenshot/POS/base.png", [Drawing.Imaging.ImageFormat]::Png) } finally { $bitmap.Dispose() }
$manifest = [ordered]@{ generatedAtUtc = ''; screenshotDirectory = 'screenshot/POS'; screens = @(
  [ordered]@{file = 'base.png'; automatic = @{width = 0; height = 0}; semantic = @{screenId = 'base'; pageType = 'base'; description = '测试语义'} }
) }
$manifest | ConvertTo-Json -Depth 8 | Set-Content "$workspace/Knowledge/manifests/POS/screens.json" -Encoding utf8
& "$scripts/Sync-ScreenshotManifest.ps1" -KnowledgeRoot "$workspace/Knowledge" -ManifestPath 'manifests/POS/screens.json'
& "$scripts/Test-ScreenshotManifest.ps1" -KnowledgeRoot "$workspace/Knowledge" -ManifestPath 'manifests/POS/screens.json'
$available = (& "$scripts/Resolve-KnowledgeBase.ps1" -ProductId POS -WorkspaceRoot $workspace | ConvertFrom-Json)
Assert ($available.status -eq 'available') 'Existing knowledge base not found.'
$synced = Get-Content "$workspace/Knowledge/manifests/POS/screens.json" -Raw | ConvertFrom-Json
Assert ($synced.screens[0].semantic.description -eq '测试语义') 'Semantic metadata was changed.'
Assert ($synced.screens[0].automatic.width -eq 20) 'Actual image width not captured.'
$synced.screens[0].automatic.width = 99
$synced | ConvertTo-Json -Depth 8 | Set-Content "$workspace/Knowledge/manifests/POS/screens.json" -Encoding utf8
Expect-Failure { & "$scripts/Test-ScreenshotManifest.ps1" -KnowledgeRoot "$workspace/Knowledge" -ManifestPath 'manifests/POS/screens.json' } 'Incorrect image metadata accepted.'

# Test remote-install mechanics against an isolated local Git fixture, not the user's remote.
$fixture = Join-Path $testRoot 'source'
New-Item -ItemType Directory -Path $fixture | Out-Null
Copy-Item -LiteralPath (Join-Path $repoRoot 'scripts'), (Join-Path $repoRoot 'skills') -Destination $fixture -Recurse
& git -C $fixture init -q -b fixture
if ($LASTEXITCODE -ne 0) { throw 'Fixture git init failed.' }
& git -C $fixture add .
if ($LASTEXITCODE -ne 0) { throw 'Fixture git add failed.' }
& git -C $fixture -c user.name=MigrationTest -c user.email=migration-test@localhost commit -qm fixture
if ($LASTEXITCODE -ne 0) { throw 'Fixture git commit failed.' }
& (Join-Path $repoRoot 'scripts/install-from-git.ps1') -RepoUrl $fixture -Branch fixture -CodexHome "$testRoot/from-git" -InstallRoot "$testRoot/checkouts" | Out-Null
Assert (Test-Path "$testRoot/from-git/skills/prd/SKILL.md") 'Git installer did not install bundle.'
Expect-Failure { & (Join-Path $repoRoot 'scripts/install-from-git.ps1') -RepoUrl $fixture -Branch nonexistent -CodexHome "$testRoot/failed" -InstallRoot "$testRoot/checkouts" } 'Failed clone did not stop installation.'
Assert (-not (Test-Path "$testRoot/failed/skills")) 'Failed clone created installed skills.'
Assert (-not (Test-Path "$testRoot/from-git/skills/prd-setup")) 'Git installer installed retired setup skill.'
Write-Host "PASS: install/dependencies/backup/isolation, retired setup exclusion, screenshot metadata and Git installer. Evidence root: $testRoot"
