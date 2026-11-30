$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:LANGSMITH_TRACING = 'false'
$env:LANGCHAIN_TRACING_V2 = 'false'
$env:OLLAMA_HOST = '127.0.0.1:11434'
$py = Join-Path (Get-Location) '.venv\Scripts\python.exe'
$log = Join-Path (Get-Location) 'runs\local-setup.log'
Start-Transcript -Path $log -Append
try {
    $deadline=(Get-Date).AddMinutes(20)
    do {
        & $py -c "import importlib.util as u; raise SystemExit(0 if u.find_spec('mcp') and u.find_spec('langgraph') else 1)"
        if($LASTEXITCODE -eq 0){break}
        Start-Sleep -Seconds 10
    } while((Get-Date) -lt $deadline)
    if($LASTEXITCODE -ne 0){throw 'MCP/LangGraph installation not verified'}
    & $py -m unittest discover -s tests -v
    if($LASTEXITCODE -ne 0){throw 'Tests failed'}
    & $py -m nexusops.mcp_smoke
    if($LASTEXITCODE -ne 0){throw 'MCP smoke test failed'}
    & $py -m pip freeze | Set-Content -Encoding ascii requirements-lock.txt
    $ollama=Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
    $deadline=(Get-Date).AddMinutes(20)
    while(-not(Test-Path $ollama) -and (Get-Date) -lt $deadline){Start-Sleep -Seconds 10}
    if(-not(Test-Path $ollama)){throw 'Ollama installation still unavailable'}
    & $ollama --version
    & $ollama list
    if($LASTEXITCODE -ne 0){throw 'Local Ollama service not available'}
    & $ollama pull qwen2.5:1.5b
    if($LASTEXITCODE -ne 0){throw 'LLM download failed'}
    & $ollama pull nomic-embed-text
    if($LASTEXITCODE -ne 0){throw 'Embedding download failed'}
    & $py -m nexusops.copilot data\sample.csv --cutoff 1692569339 --out runs\llm_sample.json
    if($LASTEXITCODE -ne 0){throw 'Live LLM smoke test failed'}
    Write-Output 'LOCAL_SETUP_AND_SMOKE_EXIT=0'
} finally {
    Stop-Transcript
}

