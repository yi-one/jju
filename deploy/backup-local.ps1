# 本地离线 Demo 备份脚本（Windows PowerShell 7）
# 用法：powershell -ExecutionPolicy Bypass -File deploy\backup-local.ps1
#       -Destination "E:\backup" 可指定备份目录
param(
    [string]$Source = "D:\jju就业平台",
    [string]$Destination = "D:\jju就业平台-backups"
)

$ErrorActionPreference = "Stop"
$stamp = Get-Date -Format "yyyyMMdd-HHmm"
$stage = Join-Path $env:TEMP "jju-offline-$stamp"
$zip = Join-Path $Destination "jju-employment-offline-$stamp.zip"

if (-not (Test-Path -LiteralPath $Source)) { throw "项目目录不存在：$Source" }
New-Item -ItemType Directory -Force -Path $Destination | Out-Null
New-Item -ItemType Directory -Force -Path $stage | Out-Null

Write-Host "==> 复制可运行文件到临时目录（排除依赖与缓存）"
$excludeDirs = @("node_modules", ".venv", "__pycache__", ".git", "logs", ".pytest_cache")
$robocopyArgs = @($Source, $stage, "/E", "/NFL", "/NDL", "/NJH", "/NJS", "/NP", "/XD") + $excludeDirs + @("/XF", "*.pyc", ".env", "*.db.bak*")
& robocopy @robocopyArgs | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy 失败，退出码 $LASTEXITCODE" }

# 包内说明：依赖目录未打包，换机时先建环境
$readme = @"
九江学院学生就业服务平台 V5 离线演示包
=====================================

本包已包含：前后端源码、frontend\dist 构建产物、SQLite 演示数据库、
往届就业模拟数据、演示附件简历、文档与部署脚本。

未包含：backend\.venv、frontend\node_modules、backend\.env。
- 在原电脑的项目目录中，依赖与 .env 仍然存在，可直接按 README 启动。
- 换到新电脑时，先执行：
  cd backend
  python -m venv .venv
  .\.venv\Scripts\pip install -r requirements.txt
  copy .env.example .env
  然后启动：
  .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8090

启动后打开 http://127.0.0.1:8090 ，演示账号 stu001 / ent001 / admin，密码 123456。
"@
Set-Content -LiteralPath (Join-Path $stage "运行说明.txt") -Value $readme -Encoding utf8

# 确保离线演示需要的产物存在
$distIndex = Join-Path $stage "frontend\dist\index.html"
if (-not (Test-Path -LiteralPath $distIndex)) {
    Write-Warning "未找到 frontend\dist，离线包需要先执行 npm run build"
}
$db = Join-Path $stage "backend\data\jju_employment.db"
if (-not (Test-Path -LiteralPath $db)) {
    Write-Warning "未找到 SQLite 数据库，首次启动会自动建库并灌入演示数据"
}

Write-Host "==> 打包：$zip"
Compress-Archive -Path (Join-Path $stage "*") -DestinationPath $zip -CompressionLevel Optimal -Force
Remove-Item -LiteralPath $stage -Recurse -Force

$size = [math]::Round((Get-Item -LiteralPath $zip).Length / 1MB, 1)
Write-Host "==> 完成：$zip（$size MB）"
Write-Host "    同机演示：按原项目目录启动；换机：见包内 运行说明.txt"
