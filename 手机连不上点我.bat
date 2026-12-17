@echo off
chcp 65001 >nul
title 镜头词条 · 让手机连上
echo.
echo   手机打不开页面的原因只有一个：Windows 防火墙没放行 8787 端口。
echo   这个窗口会把端口放开，只需要做一次（以后重装系统才要再做）。
echo.
echo   马上会弹出一个"用户账户控制"窗口 —— 点「是」。
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0_放行8787.ps1"
echo.
echo   完了。手机连同一个 WiFi，浏览器里打开电脑上显示的那个地址。
echo.
pause