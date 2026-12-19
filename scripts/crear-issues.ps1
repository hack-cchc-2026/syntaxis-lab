# Crea labels e issues en GitHub desde scripts/issues.json usando gh.
# Uso (desde la raíz del repo, Windows PowerShell 5.1 o pwsh 7):
#   powershell -ExecutionPolicy Bypass -File scripts\crear-issues.ps1
# Requiere: gh instalado, "gh auth login" hecho y permisos de escritura en el repo.
# Es idempotente: si ya existe un issue con el mismo título, lo salta.
$ErrorActionPreference = "Stop"
$repo = "hack-cchc-2026/syntaxis-lab"
$utf8 = New-Object System.Text.UTF8Encoding $false
$issues = [System.IO.File]::ReadAllText((Resolve-Path "scripts/issues.json"), $utf8) | ConvertFrom-Json

$labels = $issues | ForEach-Object { $_.labels } | Sort-Object -Unique
foreach ($l in $labels) { gh label create $l --repo $repo --force | Out-Null }

$existentes = @(gh issue list --repo $repo --state all --limit 500 --json title --jq ".[].title")
$tmp = [System.IO.Path]::GetTempFileName()
try {
  foreach ($i in $issues) {
    if ($existentes -contains $i.title) { Write-Host "Ya existe: $($i.title)"; continue }
    # El cuerpo va por archivo para no romper comillas ni saltos de línea.
    [System.IO.File]::WriteAllText($tmp, $i.body, $utf8)
    $ghArgs = @("issue", "create", "--repo", $repo, "--title", $i.title, "--body-file", $tmp)
    foreach ($l in $i.labels) { $ghArgs += @("--label", $l) }
    & gh @ghArgs
    if ($LASTEXITCODE -ne 0) { throw "Falló la creación de: $($i.title)" }
  }
} finally {
  Remove-Item $tmp -ErrorAction SilentlyContinue
}
