$ErrorActionPreference = 'Continue'
$dir = $PSScriptRoot
$list = Get-Content (Join-Path $dir 'targets.txt') | Where-Object { $_ -match '\S' }
$log = Join-Path $dir 'log.txt'
foreach ($line in $list) {
  $p = $line.Split(','); $id = $p[0]; $lat = [double]$p[1]; $lon = [double]$p[2]; $dl = [double]$p[3]; $dn = [double]$p[4]
  $out = Join-Path $dir "$id.osm"
  if ((Test-Path $out) -and ((Get-Item $out).Length -gt 2000)) { continue }
  $bb = '{0},{1},{2},{3}' -f ($lon - $dn), ($lat - $dl), ($lon + $dn), ($lat + $dl)
  try {
    Invoke-WebRequest -Uri "https://api.openstreetmap.org/api/0.6/map?bbox=$bb" -OutFile $out -TimeoutSec 90 -UseBasicParsing -UserAgent 'taiwan-campus-3d (andreajang0223-ops.github.io)'
    Add-Content $log "$id $((Get-Item $out).Length)"
  } catch { Add-Content $log "$id ERR $($_.Exception.Message)" }
  Start-Sleep -Seconds 2
}
Add-Content $log 'DONE'
Get-Content $log
