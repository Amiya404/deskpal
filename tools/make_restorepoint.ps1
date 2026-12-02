$log = 'C:\Users\maxdu\Documents\deepseek-harness\default-workspace\deskpal\tools\restorepoint.log'
$out = @()
try {
    # 系统保护是否启用
    $sr = Get-CimInstance -Namespace root\default -ClassName SystemRestore 2>$null
    $out += "SystemRestore 启用: $($sr.RestorePointType -ne $null)"
    try {
        $r = Checkpoint-Computer -Description 'DeskPal v1.0.3 dev' -RestorePointType MODIFY_SETTINGS -ErrorAction Stop
        $out += "还原点创建: 成功"
    } catch {
        $out += "还原点创建失败: $($_.Exception.Message)"
    }
    $list = Get-ComputerRestorePoint -ErrorAction SilentlyContinue | Select-Object -Last 3 Description, CreationTime
    $out += ($list | Out-String)
} catch {
    $out += "整体异常: $($_.Exception.Message)"
}
$out | Out-File -FilePath $log -Encoding utf8
