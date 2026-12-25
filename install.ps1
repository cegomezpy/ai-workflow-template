# Installs the /init-workflow skill for Claude Code.
param(
    # Path or git URL of the template that the skill will use.
    [string]$Source = "https://github.com/cegomezpy/ai-workflow-template.git",
    [string]$Destination = (Join-Path $HOME ".claude\skills")
)

$ErrorActionPreference = "Stop"

if (Test-Path -LiteralPath $Source) {
    $Source = (Resolve-Path -LiteralPath $Source).ProviderPath
}

$target = Join-Path $Destination "init-workflow"
if (Test-Path -LiteralPath $target) {
    Remove-Item -LiteralPath $target -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $Destination | Out-Null
Copy-Item -LiteralPath (Join-Path $PSScriptRoot "skills\init-workflow") -Destination $target -Recurse

$utf8WithoutBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText((Join-Path $target "template-source.txt"), $Source, $utf8WithoutBom)

Write-Host "Skill instalado en $target"
Write-Host "Abre Claude Code en tu proyecto y ejecuta /init-workflow"
