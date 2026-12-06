# Paritas model_dss.py vs mesin web. Jalankan dari mana saja:
#   powershell -ExecutionPolicy Bypass -File "dss-model-kos-jatinangor\audit\out_v3\skrip\jalankan_paritas.ps1"
# Tidak menulis ke src/ maupun database. Keluaran: audit\out_v3\paritas\ (hasil_paritas.md/.json).
$ErrorActionPreference = "Stop"
$skrip = $PSScriptRoot
$model = (Resolve-Path (Join-Path $skrip "..\..\..")).Path
$proyek = Split-Path $model -Parent
$kerja = Join-Path (Split-Path $skrip -Parent) "paritas"
$py = Join-Path $model "audit\.venv\Scripts\python.exe"
$env:PYTHONDONTWRITEBYTECODE = "1"; $env:PYTHONIOENCODING = "utf-8"; $env:PARITAS_DIR = $kerja
& $py (Join-Path $skrip "paritas_siapkan_dan_banding.py") siapkan $model $kerja
Push-Location $proyek
try { npx vitest run --config (Join-Path $skrip "vitest.paritas.mjs") } finally { Pop-Location }
& $py (Join-Path $skrip "paritas_siapkan_dan_banding.py") banding $model $kerja
