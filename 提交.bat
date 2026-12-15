@echo off
chcp 65001 >nul
cd /d %~dp0

set MSG=%*
if "%MSG%"=="" set MSG=更新

echo.
echo === 1/3 收集改动 ===
git add -A

echo === 2/3 提交 ===
git commit -m "%MSG%"
if errorlevel 1 (
  echo （没有改动，或者提交失败，下面是当前状态）
  git status --short
  goto :push
)

:push
echo === 3/3 推到 GitHub ===
git push
echo.
echo 完成。仓库地址：https://github.com/guohuizeng/lens-lexicon
pause