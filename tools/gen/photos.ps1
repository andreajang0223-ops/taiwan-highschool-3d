param([string]$list, [string]$base, [string]$sub)
$dir = $PSScriptRoot
$pd = Join-Path (Join-Path $dir 'photos') $sub
New-Item -ItemType Directory -Force -Path $pd | Out-Null
$i = 0
foreach ($name in (Get-Content (Join-Path $dir $list) -Encoding UTF8 | Where-Object { $_ -match '\S' })) {
  $i++
  $ext = [IO.Path]::GetExtension($name)
  $out = Join-Path $pd ('p{0:D2}{1}' -f $i, $ext)
  $url = $base + [uri]::EscapeDataString($name)
  try { Invoke-WebRequest -Uri $url -OutFile $out -TimeoutSec 60 -UseBasicParsing } catch { Write-Output "ERR $i $($_.Exception.Message)" }
}
Get-ChildItem $pd | ForEach-Object { "$($_.Name) $($_.Length)" }
