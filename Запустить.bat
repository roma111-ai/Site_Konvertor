@echo off
setlocal
set "SITE_KONVERTOR_BATCH=%~f0"
powershell.exe -NoProfile -Command "$data=[IO.File]::ReadAllText($env:SITE_KONVERTOR_BATCH,[Text.Encoding]::UTF8); & ([scriptblock]::Create(($data -split '(?m)^# POWERSHELL\r?$',2)[1]))"
if errorlevel 1 (
    pause
    exit /b 1
)
exit /b 0
# POWERSHELL
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $env:SITE_KONVERTOR_BATCH
Set-Location -LiteralPath $root
$server = $null

try {
    $venv = Join-Path $root '.venv'
    $python = Join-Path $venv 'Scripts\python.exe'
    if (!(Test-Path -LiteralPath $python)) {
        Write-Host 'Создаю среду Python…'
        $installed = Get-Command python.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($installed -and $installed.Source -notlike '*\Microsoft\WindowsApps\*') {
            & $installed.Source -m venv $venv
        } elseif (Get-Command py.exe -ErrorAction SilentlyContinue) {
            & py.exe -3 -m venv $venv
        } else {
            throw 'Установите Python 3.11 или новее с опцией Add Python to PATH.'
        }
        if ($LASTEXITCODE) { throw 'Не удалось создать среду Python. Проверьте установку Python.' }
    }

    $env:Path = "$(Split-Path -Parent $python);$env:Path"
    & $python -c 'import importlib.util,sys; sys.exit(0 if all(importlib.util.find_spec(m) for m in (''PIL'',''numpy'',''reportlab'',''imageio_ffmpeg'')) else 1)'
    if ($LASTEXITCODE) {
        Write-Host 'Устанавливаю пакеты Python… Первый запуск может занять несколько минут.'
        & $python -m pip install --disable-pip-version-check -r backend/requirements.txt
        if ($LASTEXITCODE) { throw 'Не удалось установить пакеты Python. Проверьте интернет и запустите файл снова.' }
    }

    $executable = Join-Path $root 'build\Release\server.exe'
    $built = Get-Item -LiteralPath $executable -ErrorAction SilentlyContinue
    $newestSource = Get-ChildItem -LiteralPath 'backend/src' -File -Recurse |
        Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 1
    if (!$built -or $newestSource.LastWriteTimeUtc -gt $built.LastWriteTimeUtc -or
        (Get-Item -LiteralPath 'backend/CMakeLists.txt').LastWriteTimeUtc -gt $built.LastWriteTimeUtc) {
        $cmake = $null
        $vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
        if (Test-Path -LiteralPath $vswhere) {
            $visualStudio = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
            if ($visualStudio) {
                $bundled = Join-Path $visualStudio 'Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe'
                if (Test-Path -LiteralPath $bundled) { $cmake = $bundled }
            }
        }
        if (!$cmake) {
            $cmake = (Get-Command cmake.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1).Source
        }
        if (!$cmake) { throw 'Установите Visual Studio с компонентом «Разработка классических приложений на C++» и CMake.' }

        Write-Host 'Собираю сервер…'
        & $cmake -S backend -B build
        if ($LASTEXITCODE) { throw 'CMake не смог настроить сборку. Подробности выше.' }
        & $cmake --build build --config Release
        if ($LASTEXITCODE -or !(Test-Path -LiteralPath $executable)) { throw 'Не удалось собрать сервер. Подробности выше.' }
    }

    $listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 8080)
    try {
        $listener.Start()
    } catch [Net.Sockets.SocketException] {
        $listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 0)
        $listener.Start()
    }
    $port = $listener.LocalEndpoint.Port
    $listener.Stop()
    $url = "http://127.0.0.1:$port"

    $start = [Diagnostics.ProcessStartInfo]::new($executable, "$port")
    $start.WorkingDirectory = $root
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardInput = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $server = [Diagnostics.Process]::Start($start)
    $server.StandardInput.Close()
    $null = $server.StandardOutput.ReadToEndAsync()
    $null = $server.StandardError.ReadToEndAsync()

    $ready = $false
    for ($attempt = 0; $attempt -lt 30 -and !$server.HasExited; $attempt++) {
        try {
            if ((Invoke-RestMethod -Uri "$url/api/ping" -TimeoutSec 1).ok) {
                $ready = $true
                break
            }
        } catch {
            Start-Sleep -Milliseconds 250
        }
    }
    if (!$ready) { throw 'Сервер не ответил на запрос проверки.' }

    Write-Host "Сайт запущен $url"
    if ($env:SITE_KONVERTOR_NO_BROWSER -ne '1') { Start-Process $url }
    $null = Read-Host 'Нажмите Enter, чтобы остановить сервер'
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
} finally {
    if ($server) {
        if (!$server.HasExited) { $server.Kill() }
        $server.Dispose()
    }
}
