# Site_Konvertor

## Как собрать и запустить бэк

Для Windows нужны Python 3.11, CMake и Visual Studio с компонентом «Разработка классических приложений на C++». Откройте Developer PowerShell в корне проекта. При первой установке нужен интернет для пакетов и заголовка cpp-httplib.

```powershell
python -m venv .venv
$env:Path = "$PWD\.venv\Scripts;$env:Path"
python -m pip install -r backend/requirements.txt -r tests/requirements.txt
cmake -S backend -B build -G "Visual Studio 18 2026" -A x64
cmake --build build --config Release
.\build\Release\server.exe
```

Для Visual Studio 2022 замените имя генератора на `Visual Studio 17 2022`. В новом терминале повторите строку с $env:Path. Откройте http://127.0.0.1:8080. Остановка сервера по Ctrl+C.

## Тесты

После сборки запустите `python -m pytest tests -q -s` в той же среде. Тесты сами поднимают сервер на свободном порту и останавливают его. [Ручные сценарии](docs/test_checklist.md).

