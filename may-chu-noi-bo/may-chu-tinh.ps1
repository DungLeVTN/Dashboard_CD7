# =====================================================================
#  May chu tinh du phong cho Dashboard XLDV-Fiber (Windows, khong can cai them gi)
#  Dung khi may chu khong co Node.js. Chi phuc vu trang va du lieu trong du-lieu\
#  (khong co thong bao, quan tri, AI).
#  Chay: powershell -ExecutionPolicy Bypass -File may-chu-noi-bo\may-chu-tinh.ps1 [-Port 8080]
#  Mo cho may khac trong LAN can chay PowerShell "Run as administrator" (hoac da cap urlacl).
# =====================================================================
param([int]$Port = 8080)
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$DenyTop = @('api', 'may-chu-noi-bo', 'node_modules', 'test', 'cong-cu')
$Mime = @{
  '.html' = 'text/html; charset=utf-8'; '.htm' = 'text/html; charset=utf-8'; '.js' = 'text/javascript; charset=utf-8'
  '.css' = 'text/css; charset=utf-8'; '.json' = 'application/json; charset=utf-8'; '.gz' = 'application/gzip'
  '.xlsx' = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'; '.md' = 'text/markdown; charset=utf-8'
  '.png' = 'image/png'; '.jpg' = 'image/jpeg'; '.svg' = 'image/svg+xml'; '.ico' = 'image/x-icon'; '.txt' = 'text/plain; charset=utf-8'
}

$listener = New-Object System.Net.HttpListener
$listener.Prefixes.Add("http://+:$Port/")
$lanOk = $true
try { $listener.Start() } catch {
  $lanOk = $false
  $listener = New-Object System.Net.HttpListener
  $listener.Prefixes.Add("http://localhost:$Port/")
  $listener.Start()
}
Write-Host 'Dashboard XLDV-Fiber - may chu tinh (PowerShell) dang chay'
Write-Host "  Mo tren may nay: http://localhost:$Port/"
if ($lanOk) {
  try {
    Get-NetIPAddress -AddressFamily IPv4 -ErrorAction Stop | Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' } |
      ForEach-Object { Write-Host "  Mo tu may khac : http://$($_.IPAddress):$Port/" }
  } catch { Write-Host "  Mo tu may khac : http://<dia-chi-IP-may-chu>:$Port/" }
} else {
  Write-Host '  CHU Y: chi mo duoc tren chinh may nay. De may khac trong LAN vao duoc, chay bang quyen Administrator'
  Write-Host "  hoac chay mot lan (quyen Administrator): netsh http add urlacl url=http://+:$Port/ user=Everyone"
}
Write-Host 'Nhan Ctrl+C de dung.'

function Send-Status($res, [int]$code) {
  $res.StatusCode = $code
  $b = [System.Text.Encoding]::UTF8.GetBytes("$code")
  $res.ContentType = 'text/plain'
  $res.OutputStream.Write($b, 0, $b.Length)
}

try {
  while ($listener.IsListening) {
    $ctx = $listener.GetContext()
    $req = $ctx.Request; $res = $ctx.Response
    try {
      $rel = [System.Uri]::UnescapeDataString($req.Url.AbsolutePath)
      $parts = @($rel.Split('/') | Where-Object { $_ -ne '' })
      $bad = ($req.HttpMethod -ne 'GET' -and $req.HttpMethod -ne 'HEAD') -or
             ($parts | Where-Object { $_.StartsWith('.') -or $_.Contains('\') -or $_.Contains(':') }) -or
             ($parts.Count -gt 0 -and $DenyTop -contains $parts[0]) -or
             ($parts.Count -eq 1 -and $parts[0] -match '\.(bat|sh|ps1|env)$')
      if ($bad) { Send-Status $res 404; continue }
      $file = if ($parts.Count -eq 0) { Join-Path $Root 'index.html' } else { Join-Path $Root ($parts -join [System.IO.Path]::DirectorySeparatorChar) }
      if (Test-Path -LiteralPath $file -PathType Container) { $file = Join-Path $file 'index.html' }
      $full = [System.IO.Path]::GetFullPath($file)
      if (-not $full.StartsWith($Root, [System.StringComparison]::OrdinalIgnoreCase) -or -not (Test-Path -LiteralPath $full -PathType Leaf)) { Send-Status $res 404; continue }
      $fi = Get-Item -LiteralPath $full
      $etag = '"' + $fi.Length + '-' + $fi.LastWriteTimeUtc.Ticks + '"'
      $res.Headers['ETag'] = $etag
      $res.Headers['Last-Modified'] = $fi.LastWriteTimeUtc.ToString('R')
      $res.Headers['Cache-Control'] = 'no-cache'
      if ($req.Headers['If-None-Match'] -eq $etag) { $res.StatusCode = 304; continue }
      $ext = $fi.Extension.ToLower()
      $res.ContentType = if ($Mime.ContainsKey($ext)) { $Mime[$ext] } else { 'application/octet-stream' }
      $res.ContentLength64 = $fi.Length
      if ($req.HttpMethod -eq 'GET') {
        $fs = [System.IO.File]::OpenRead($full)
        try { $fs.CopyTo($res.OutputStream) } finally { $fs.Close() }
      }
    } catch {
      try { Send-Status $res 500 } catch { }
    } finally {
      try { $res.Close() } catch { }
    }
  }
} finally {
  $listener.Stop()
}
