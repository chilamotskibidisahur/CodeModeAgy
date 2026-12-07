$ErrorActionPreference = "Stop"
$repoUrl = "https://github.com/chilamotskibidisahur/CodeModeAgy.git"
$toolsDir = Join-Path $env:USERPROFILE ".gemini\tools"
$targetDir = Join-Path $toolsDir "CodeModeAgy"
$legacyDir = Join-Path $toolsDir "code-mode-antigravity"

if ((Test-Path -LiteralPath $legacyDir) -and -not (Test-Path -LiteralPath $targetDir)) {
    $targetDir = $legacyDir
}

New-Item -ItemType Directory -Force -Path $toolsDir | Out-Null

if (Test-Path -LiteralPath (Join-Path $targetDir ".git")) {
    Write-Host "[CodeModeAgy] Updating existing checkout at $targetDir ..."
    git -C $targetDir pull --ff-only
} else {
    Write-Host "[CodeModeAgy] Cloning $repoUrl -> $targetDir ..."
    git clone $repoUrl $targetDir
}

python -u (Join-Path $targetDir "install_antigravity.py") --write @args
python -u (Join-Path $targetDir "install_antigravity.py") --doctor
