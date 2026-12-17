# Copy the skills, agents and the /de-gate command into a repository (Windows).
#   install.cmd C:\path\to\repo           never overwrites: stops if a file differs
#   install.cmd C:\path\to\repo -Force    replaces the kit's own files; the filled profile is kept
param(
    [Parameter(Mandatory = $true, Position = 0)][string]$Repo,
    [switch]$Force
)
$ErrorActionPreference = 'Stop'

if (-not (Test-Path -LiteralPath $Repo -PathType Container)) {
    Write-Host "Folder not found: $Repo"
    exit 1
}
$source = Join-Path $PSScriptRoot '.claude'
$target = Join-Path (Resolve-Path -LiteralPath $Repo).ProviderPath '.claude'

$files = Get-ChildItem -LiteralPath $source -Recurse -File -Force |
    Where-Object { $_.Name -ne '.DS_Store' } |
    ForEach-Object { $_.FullName.Substring($source.Length + 1) }

$conflicts = @($files | Where-Object {
    $existing = Join-Path $target $_
    (Test-Path -LiteralPath $existing) -and
        (Get-FileHash -LiteralPath $existing).Hash -ne (Get-FileHash -LiteralPath (Join-Path $source $_)).Hash
})
foreach ($file in $conflicts) { Write-Host "differs: $(Join-Path $target $file)" }
if ($conflicts.Count -gt 0 -and -not $Force) {
    Write-Host 'Nothing was copied. Compare the files, then run again with -Force to replace them.'
    exit 2
}

foreach ($file in $files) {
    $destination = Join-Path $target $file
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $destination) | Out-Null
    Copy-Item -LiteralPath (Join-Path $source $file) -Destination $destination -Force
}

$profileFile = Join-Path $target 'de-profile.md'
if (Test-Path -LiteralPath $profileFile) {
    Write-Host "kept: $profileFile"
} else {
    Copy-Item -LiteralPath (Join-Path $source 'de-profile.template.md') -Destination $profileFile
    Write-Host "created: $profileFile - fill it in"
}
Write-Host 'Done. Restart Claude Code in the repository and type /de-architect'
exit 0
