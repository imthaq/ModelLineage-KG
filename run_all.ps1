# Rebuild everything and run every check on Windows (PowerShell 5.1 or 7).
# Needs Python 3.10+ and:  pip install rdflib owlrl networkx matplotlib pyshacl pandas
# If scripts are blocked:  Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:PYTHONUTF8 = "1"; $env:PYTHONIOENCODING = "utf-8"      # avoids cp1252 errors and keeps output files UTF-8

function Py { & python @args; if ($LASTEXITCODE -ne 0) { throw "FAILED: python $args" } }
function PyToFile([string]$script, [string]$out) {           # cmd keeps the bytes exactly as Python writes them
    $outWin = $out -replace "/", "\"
    cmd /c "python $script > $outWin"; if ($LASTEXITCODE -ne 0) { throw "FAILED: python $script" }
}

Py Code/test_prepare.py                                      # offline unit test of the Hub-conversion + build normalisation logic
$legacy = & python Code/expected_stats.py Dataset/first_build_seed_143.csv --legacy
$hit = $legacy | Select-String -Pattern '2265|922'
if (($hit | Measure-Object).Count -ne 2) { throw "regression check failed: expected both 2265 and 922" }           # regression: first-build logic must give 2265 stored / 922 inferred
if (-not $hit) { throw "regression check failed" } else { $hit | ForEach-Object { $_.Line } }
Py Code/test_fetch_expand.py                                 # offline unit test of the Hub-API expansion logic (fake Hub)
if (-not $env:KG_DATASET) { Py Code/make_seed_csv.py }       # writes Dataset/curated_seed_models.csv (skipped when KG_DATASET = Dataset/expanded_models.csv)
Py Code/build_kg.py                                          # CSV -> stored + inferred graphs, stats.json
Py Code/expected_stats.py --compare                          # independent re-computation must MATCH stats.json
PyToFile "Code/validate_shacl.py" "Results/shacl_validation.txt"
Get-Content Results/shacl_validation.txt
if (-not (Select-String -Path Results/shacl_validation.txt -Pattern 'conforms: True' -Quiet)) { throw "SHACL does not conform" }
Py Code/run_queries.py                                       # Results/*.csv + query_results.md
PyToFile "Code/expected_results.py" "Results/expected_rows_from_csv.txt"
Py Code/inference_examples.py                                # "ok - 6 inference examples verified"
Py Code/make_figures.py                                      # Visualization/*.png
Write-Host "ALL STEPS FINISHED" -ForegroundColor Green
