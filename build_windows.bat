@echo off
setlocal
cd /d "%~dp0"

set PY=
py -3 -c "import sys; assert sys.version_info >= (3,10)" >nul 2>nul && set PY=py -3
if defined PY goto have_python
python -c "import sys; assert sys.version_info >= (3,10)" >nul 2>nul && set PY=python
if defined PY goto have_python

echo Python 3.10+ was not found (the Microsoft Store stub does not count).
echo Downloading Python 3.12.8 from python.org ...
curl.exe -L --retry 3 -o python-installer.exe "https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe"
if not exist python-installer.exe powershell -NoProfile -Command "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing 'https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe' -OutFile python-installer.exe"
if not exist python-installer.exe goto fail
powershell -NoProfile -Command "if ((Get-AuthenticodeSignature python-installer.exe).Status -ne 'Valid') { exit 1 }"
if errorlevel 1 (
  echo [ERROR] Python installer signature check failed.
  goto fail
)
echo Installing Python for the current user (silent) ...
python-installer.exe /quiet InstallAllUsers=0 PrependPath=1 Include_pip=1 Include_tcltk=1 Include_launcher=1
set PY=%LocalAppData%\Programs\Python\Python312\python.exe
if not exist "%PY%" (
  echo [ERROR] Python installation seems to have failed.
  echo Please install Python manually from https://www.python.org/
  echo and tick "Add python.exe to PATH", then run this file again.
  goto fail
)

:have_python
echo Using Python:
%PY% --version
if errorlevel 1 goto fail

echo === Creating virtual environment ===
if exist .venv if not exist .venv\Scripts\python.exe rmdir /s /q .venv
if not exist .venv %PY% -m venv .venv
if not exist .venv\Scripts\python.exe goto fail
call .venv\Scripts\activate.bat

python -c "import numpy, tkinterdnd2, PyInstaller" >nul 2>nul
if errorlevel 1 (
  echo === Installing packages (numpy, tkinterdnd2, pyinstaller) ===
  python -m pip install --upgrade pip
  python -m pip install numpy tkinterdnd2 "pyinstaller>=6.10"
  if errorlevel 1 goto fail
) else (
  echo === Packages already installed, skipping pip ===
)

echo === Preparing ffmpeg ===
if not exist vendor mkdir vendor
if exist vendor\ffmpeg.exe if exist vendor\ffprobe.exe goto have_ffmpeg
if exist ffmpeg.zip del ffmpeg.zip
curl.exe -fL --retry 2 --retry-delay 2 -o ffmpeg.zip "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
if not exist ffmpeg.zip curl.exe -fL --retry 2 --retry-delay 2 -o ffmpeg.zip "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
if not exist ffmpeg.zip goto ffmpeg_fail
powershell -NoProfile -Command "Expand-Archive -Force ffmpeg.zip ffmpeg_extract; $f=Get-ChildItem -Recurse ffmpeg_extract -Filter ffmpeg.exe | Select-Object -First 1; if ($f) { Copy-Item $f.FullName vendor\ffmpeg.exe }; $p=Get-ChildItem -Recurse ffmpeg_extract -Filter ffprobe.exe | Select-Object -First 1; if ($p) { Copy-Item $p.FullName vendor\ffprobe.exe }"
goto have_ffmpeg_check
:ffmpeg_fail
echo [ERROR] ffmpeg download failed. Check your internet connection,
echo then run this file again.
goto fail
:have_ffmpeg_check
if not exist vendor\ffmpeg.exe (
  echo [ERROR] ffmpeg download failed.
  echo Put ffmpeg.exe and ffprobe.exe into the vendor folder manually,
  echo then run this file again.
  goto fail
)
:have_ffmpeg

echo === Building exe (onedir folder format, a few minutes) ===
if exist FartSplitter\FartSplitter.exe del FartSplitter\FartSplitter.exe
python -m PyInstaller --noconfirm --onedir --distpath . --windowed --noupx --name FartSplitter --icon app.ico --add-data "app.ico;." --version-file version_info.txt --add-binary "vendor\ffmpeg.exe;." --add-binary "vendor\ffprobe.exe;." --collect-all tkinterdnd2 --exclude-module scipy --exclude-module matplotlib fart_splitter_gui.py
if errorlevel 1 goto fail

echo === Assembling release package ===
set REL=release\FartSplitter-v1.1.1
if exist release rmdir /s /q release
mkdir %REL%
xcopy /e /i /q FartSplitter %REL% >nul
copy /y README.md %REL%\ >nul
copy /y THIRD_PARTY_NOTICES.txt %REL%\ >nul
mkdir %REL%\output
mkdir %REL%\licenses
powershell -NoProfile -Command "Get-ChildItem -Recurse ffmpeg_extract -Include 'LICENSE*','COPYING*' -ErrorAction SilentlyContinue | ForEach-Object { Copy-Item $_.FullName ('%REL%\licenses\ffmpeg_' + $_.Name) -Force }"
powershell -NoProfile -Command "$h=(Get-FileHash '%REL%\FartSplitter.exe' -Algorithm SHA256).Hash.ToLower(); Set-Content -Encoding ascii '%REL%\SHA256SUMS.txt' ($h + '  FartSplitter.exe')"
powershell -NoProfile -Command "Compress-Archive -Force -Path 'release\FartSplitter-v1.1.1' -DestinationPath 'release\FartSplitter-v1.1.1-windows.zip'"

if exist build rmdir /s /q build

echo.
echo ============================================================
echo  Done.
echo  For yourself:  FartSplitter\FartSplitter.exe
echo  For sharing:   release\FartSplitter-v1.1.1-windows.zip
echo  NOTE: the exe is unsigned, so SmartScreen may warn on
echo  first launch. If Defender warns, choose "More info"
echo  then "Run anyway".
echo  "Run anyway".
echo ============================================================
pause
exit /b 0

:fail
echo.
echo [FAILED] Please check the error above.
pause
exit /b 1
