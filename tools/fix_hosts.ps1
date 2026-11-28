# 管理员运行：备份 hosts，注释掉指向 127.0.0.1 的 GitHub 记录，然后刷新 DNS
$ErrorActionPreference = 'Stop'
$hosts = "$env:SystemRoot\System32\drivers\etc\hosts"
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$backup = "$hosts.bak-$stamp"
Copy-Item $hosts $backup -Force

$lines = Get-Content $hosts -Encoding UTF8
$out = New-Object System.Collections.Generic.List[string]
$changed = 0
foreach ($line in $lines) {
    if ($line -match '^\s*127\.0\.0\.1\s+' -and $line -match 'github') {
        $out.Add('# [deskpal] ' + $line)
        $changed++
    } else {
        $out.Add($line)
    }
}
if ($changed -gt 0) {
    Set-Content -Path $hosts -Value $out -Encoding UTF8
}
ipconfig /flushdns | Out-Null

$msg = "hosts 已处理：注释 $changed 行`n备份：$backup"
Write-Host $msg
try {
    Add-Type -AssemblyName System.Windows.Forms
    [System.Windows.Forms.MessageBox]::Show($msg, 'DeskPal hosts 修复') | Out-Null
} catch {}
