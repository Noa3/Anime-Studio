@echo off
rem The same as setup.py, for a Windows without Python: setup.cmd check, setup.cmd all --root D:\AnimeStudio --hermes-home ...
setlocal
set "PYTHONUTF8=1"
py -3 -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>nul && goto withpy
python -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>nul && goto withpython
set "U=%~dp0.uv"
if exist "%U%\uv.exe" goto withuv
echo No Python here. Loading uv 0.13.5 into %U%, it brings one that stays in this folder.
mkdir "%U%" 2>nul
curl.exe -sSfL -o "%U%\uv.zip" https://github.com/astral-sh/uv/releases/download/0.13.5/uv-x86_64-pc-windows-msvc.zip || exit /b 1
certutil -hashfile "%U%\uv.zip" SHA256 | findstr /i a38b8d1902b7cfbc76b423ba1bb456f623f42064cdc72628b6075b89afd1019a >nul || (echo uv.zip has the wrong SHA-256 & del "%U%\uv.zip" & exit /b 1)
tar.exe -xf "%U%\uv.zip" -C "%U%" || exit /b 1
:withuv
set "UV_CACHE_DIR=%U%\cache"
set "UV_PYTHON_INSTALL_DIR=%U%\python"
"%U%\uv.exe" run --quiet --no-project --managed-python --python 3.12 "%~dp0setup.py" %*
exit /b %ERRORLEVEL%
:withpy
py -3 "%~dp0setup.py" %*
exit /b %ERRORLEVEL%
:withpython
python "%~dp0setup.py" %*
exit /b %ERRORLEVEL%
