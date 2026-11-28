param([string]$list, [string]$layer = 'PHOTO2')
$dir = $PSScriptRoot
$td = Join-Path (Join-Path $dir 'tiles') $layer
New-Item -ItemType Directory -Force -Path $td | Out-Null
$n = 0
foreach ($line in (Get-Content (Join-Path $dir $list) | Where-Object { $_ -match '\S' })) {
  $p = $line.Split(','); $z = $p[0]; $x = $p[1]; $y = $p[2]
  $ext = if ($layer -eq 'PHOTO2') { 'jpg' } else { 'png' }
  $out = Join-Path $td "$z-$x-$y.$ext"
  if (Test-Path $out) { continue }
  try {
    Invoke-WebRequest -Uri "https://wmts.nlsc.gov.tw/wmts/$layer/default/GoogleMapsCompatible/$z/$y/$x" -OutFile $out -TimeoutSec 30 -UseBasicParsing -UserAgent 'taiwan-campus-3d'
    $n++
  } catch { Write-Output "ERR $z/$x/$y $($_.Exception.Message)" }
}
"$layer new=$n total=$((Get-ChildItem $td).Count)"
