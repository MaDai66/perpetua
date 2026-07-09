# Cross-platform install (Windows PowerShell). perpetua is pure stdlib.
$ErrorActionPreference = "Stop"
$py = if ($env:PYTHON) { $env:PYTHON } else { "python" }
Write-Host "Using: $(& $py --version)"
& $py -m pip install -e ".[dev]"
Write-Host "Running tests..."
& $py -m pytest -q
Write-Host ""
Write-Host "Done. Try: $py examples\demo.py   |   $py -m perpetua.report"
