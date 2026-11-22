param([int]$Port=8000,[string]$Python='')
$ErrorActionPreference='Stop'
$project=Split-Path $PSScriptRoot -Parent
$localWork='C:\Users\ADMIN\Documents\Codex\2026-11-16\https-github-com-groupnlp1-doanchuyennghanh2-https\work'
if(-not $Python){
  $Python=Join-Path $project '.venv\Scripts\python.exe'
  if(-not(Test-Path -LiteralPath $Python)){$Python=Join-Path $localWork 'phase4-venv\Scripts\python.exe'}
}
if(-not(Test-Path -LiteralPath $Python)){throw 'Không tìm thấy Python. Truyền -Python đường dẫn python.exe của môi trường đã cài dependencies.'}
$probe=New-Object System.Net.Sockets.TcpClient
try{$connection=$probe.ConnectAsync('127.0.0.1',$Port);$listener=$connection.Wait(1000) -and $probe.Connected}catch{$listener=$false}finally{$probe.Dispose()}
if($listener){
  try{$health=Invoke-RestMethod -Uri "http://127.0.0.1:$Port/api/health" -TimeoutSec 3}catch{$health=$null}
  if($health.status -eq 'success' -and $health.message -like '*Meeting AI*'){
    Write-Host "Meeting AI đang chạy: http://127.0.0.1:$Port/workspace.html"
    Write-Host 'Nếu vừa cập nhật mã nguồn, dừng cửa sổ backend cũ bằng Ctrl+C rồi chạy lại.'
    return
  }
  throw "Cổng $Port đang do ứng dụng khác sử dụng. Chạy lại với -Port 8002."
}
$env:PYTHONUTF8='1';$env:PYTHONIOENCODING='utf-8';$env:PYTHONUNBUFFERED='1';$env:MEETING_AI_CPU_THREADS='4'
if(-not(Get-Command ffmpeg -ErrorAction SilentlyContinue)){
  $tool=Get-ChildItem (Join-Path $localWork 'ffmpeg') -Filter ffmpeg.exe -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
  if(-not $tool){throw 'Chưa có FFmpeg trên PATH.'}
  $env:PATH=$tool.DirectoryName+';'+$env:PATH
}
$cache=Join-Path $localWork 'phase4-model-cache'
if(Test-Path -LiteralPath $cache){$env:PHASE4_MODEL_CACHE=$cache}
$env:PHASE4_CLASSIFIER_JSON=Join-Path $project 'models\phase4-classical\classifier.json'
Set-Location -LiteralPath $project
& $Python -X utf8 -m uvicorn backend.main:app --host 127.0.0.1 --port $Port
