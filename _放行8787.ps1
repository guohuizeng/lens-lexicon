$ErrorActionPreference = "SilentlyContinue"

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    # 自己再启动一次，这次带管理员权限；用户只需要在弹窗里点"是"
    Start-Process powershell -Verb RunAs -ArgumentList @(
        "-NoProfile",
        "-ExecutionPolicy", "Bypass",
        "-File", "`"$PSCommandPath`""
    ) -Wait
    exit
}

# 按端口放行，不绑定某个 python.exe —— 重装 Python 换了路径也不会失效
New-NetFirewallRule -DisplayName "镜头词条 8787" `
    -Direction Inbound -LocalPort 8787 -Protocol TCP `
    -Action Allow -Profile Any | Out-Null

$rule = Get-NetFirewallRule -DisplayName "镜头词条 8787" -ErrorAction SilentlyContinue
if ($rule) {
    Write-Host ""
    Write-Host "  已放行 8787 端口，手机现在可以连了。" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "  没加上（可能被组策略挡住了），把下面这句话发给我：" -ForegroundColor Yellow
    Write-Host "  New-NetFirewallRule 执行失败"
}
Write-Host ""
Start-Sleep -Seconds 2