# Quality gate (FR-M1-01, AC-01.2): ruff check + ruff format --check + pytest -q
# Windows equivalent of scripts/check
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

ruff check src tests
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
ruff format --check src tests
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
pytest -q -rs
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
