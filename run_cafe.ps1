$projectDir = 'C:\cafemenu'
$manage = Join-Path $projectDir 'manage.py'

if (-not (Test-Path $manage)) {
    Write-Host "پیدا نشد: $manage" -ForegroundColor Red
    Read-Host "برای بستن پنجره Enter بزن"
    exit 1
}

Set-Location $projectDir

# باز کردن خودکار مرورگر بعد از 2 ثانیه در پسزمینه
Start-Job -ScriptBlock {
    Start-Sleep -Seconds 2
    Start-Process "http://127.0.0.1:8000/admin"
} | Out-Null

# اجرای سرور جنگو
python manage.py runserver 127.0.0.1:8000
