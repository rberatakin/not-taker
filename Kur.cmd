@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "mode="
if /i "%~1"=="--check" set "mode=--check"
if /i "%~1"=="--yes" set "mode=--yes"
if not "%~2"=="" goto usage
if not "%~1"=="" if not defined mode goto usage
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "runtime="
for %%P in (python3.13.exe python.exe) do (
    if not defined runtime if not "%%~$PATH:P"=="" (
        "%%~$PATH:P" -I -S -B -c "import sys,sysconfig;sys.exit(not (sys.implementation.name=='cpython' and sys.version_info[:2]==(3,13) and sysconfig.get_platform()=='win-amd64' and not sysconfig.get_config_var('Py_GIL_DISABLED')))" >nul 2>&1
        if not errorlevel 1 set "runtime=%%~$PATH:P"
    )
)
if not defined runtime (
    echo Windows x64 icin standart Python 3.13 x64 bulunamadi.
    echo https://www.python.org/downloads/windows/
    echo Python 3.13 x64 kurulumunda "Add Python to PATH" secenegini kullan.
    echo Ardindan Kur.cmd dosyasini yeniden ac.
    if not defined mode pause
    exit /b 1
)
"%runtime%" -I -S -B -X utf8 "%~dp0install.py" %mode%
set "status=%errorlevel%"
if not defined mode pause
exit /b %status%

:usage
echo Kur.cmd [--check ^| --yes]
exit /b 2
