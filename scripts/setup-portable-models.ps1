$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:LANGSMITH_TRACING='false'
$env:LANGCHAIN_TRACING_V2='false'
$py=Join-Path (Get-Location) '.venv\Scripts\python.exe'
& $py -m nexusops.portable_models
if($LASTEXITCODE -ne 0){throw 'Download or checksum failed'}
$server=(Get-ChildItem models\runtime -Recurse -Filter llama-server.exe | Select-Object -First 1).FullName
if(-not $server){throw 'Runtime missing'}
$root=(Get-Location).Path
$chat=Start-Process -FilePath $server -ArgumentList @('-m',"$root\models\qwen.gguf",'--host','127.0.0.1','--port','8766','-c','2048','-t','4','--alias','qwen') -WorkingDirectory $root -RedirectStandardOutput "$root\runs\llama-chat.stdout.log" -RedirectStandardError "$root\runs\llama-chat.stderr.log" -PassThru
$emb=Start-Process -FilePath $server -ArgumentList @('-m',"$root\models\nomic.gguf",'--host','127.0.0.1','--port','8767','--embedding','--pooling','mean','-c','4096','-t','2','--alias','nomic') -WorkingDirectory $root -RedirectStandardOutput "$root\runs\llama-embed.stdout.log" -RedirectStandardError "$root\runs\llama-embed.stderr.log" -PassThru
Write-Output "Chat process $($chat.Id), embedding process $($emb.Id)"
& $py -c "import time,urllib.request; deadline=time.monotonic()+180; urls=['http://127.0.0.1:8766/health','http://127.0.0.1:8767/health']; exec('while urls and time.monotonic()<deadline:\n try:\n  with urllib.request.urlopen(urls[0],timeout=2) as r:\n   if r.status==200: urls.pop(0)\n except Exception: time.sleep(2)'); raise SystemExit(bool(urls))"
if($LASTEXITCODE -ne 0){throw 'Model servers not healthy'}
& $py -m nexusops.copilot data\sample.csv --cutoff 1692569339 --backend llama --out runs\llm_sample.json
if($LASTEXITCODE -ne 0){throw 'Local model smoke failed'}
Write-Output 'PORTABLE_MODEL_SMOKE_EXIT=0'

