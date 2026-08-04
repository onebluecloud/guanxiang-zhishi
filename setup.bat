@echo off
REM bazi-ziwei skill - Windows installer
REM ASCII-only on purpose: chcp/UTF-8 tricks desync the cmd parser on some
REM Windows builds (verified failure mode). Mac/Linux users: setup.sh
REM What this script does is limited to:
REM   - copy this folder into detected agent skills paths (Level 1)
REM   - optionally (Level 2) install knowledge-mcp via uv and run inject_kg.py
REM It never touches anything outside <skills>\bazi-ziwei*.

setlocal enabledelayedexpansion

set "SCRIPT_DIR=%~dp0"
set "SCRIPT_DIR=%SCRIPT_DIR:~0,-1%"
set "SKILL_NAME=bazi-ziwei"

echo ==========================================
echo  bazi-ziwei skill - Windows setup
echo ==========================================
echo.

REM ====== detect installed AI agents ======
set "TARGETS_COUNT=0"

if exist "%USERPROFILE%\.claude" (
    set /a TARGETS_COUNT+=1
    set "TARGET_!TARGETS_COUNT!=%USERPROFILE%\.claude\skills"
    set "LABEL_!TARGETS_COUNT!=Claude Code (~/.claude/skills/)"
)
if exist "%USERPROFILE%\.agents" (
    set /a TARGETS_COUNT+=1
    set "TARGET_!TARGETS_COUNT!=%USERPROFILE%\.agents\skills"
    set "LABEL_!TARGETS_COUNT!=Codex CLI (~/.agents/skills/)"
)
if exist "%USERPROFILE%\.config\opencode" (
    set /a TARGETS_COUNT+=1
    set "TARGET_!TARGETS_COUNT!=%USERPROFILE%\.config\opencode\skills"
    set "LABEL_!TARGETS_COUNT!=OpenCode (~/.config/opencode/skills/)"
)

if "!TARGETS_COUNT!"=="0" (
    set "TARGETS_COUNT=1"
    set "TARGET_1=%USERPROFILE%\.claude\skills"
    set "LABEL_1=Claude Code (~/.claude/skills/) [default]"
    echo No agent tool detected. Will install to the Claude Code path.
    echo If you use Codex CLI or OpenCode, install manually - see README.
    echo.
)

echo Detected agent tools:
for /L %%i in (1,1,!TARGETS_COUNT!) do (
    echo   %%i. !LABEL_%%i!
)
echo.
echo Install mode:
echo   1^) Level 1: lightweight, zero dependencies (recommended)
echo   2^) Level 2: advanced, LightRAG semantic search (needs uv + API key)
echo.
set "mode="
set /p mode="Choose [1/2] (default 1): "
if not "%mode%"=="2" set "mode=1"

echo.
echo [1/3] Copying skill to detected tools
for /L %%i in (1,1,!TARGETS_COUNT!) do (
    set "TARGET_DIR=!TARGET_%%i!"
    set "TARGET_PATH=!TARGET_DIR!\%SKILL_NAME%"
    if not exist "!TARGET_DIR!" mkdir "!TARGET_DIR!"
    if exist "!TARGET_PATH!" (
        echo    !TARGET_PATH! exists - keeping it as .bak
        if exist "!TARGET_PATH!.bak" (
            echo    WARNING: replacing previous backup !TARGET_PATH!.bak
            rmdir /s /q "!TARGET_PATH!.bak" 2>nul
        )
        move /y "!TARGET_PATH!" "!TARGET_PATH!.bak" > nul
    )
    xcopy "%SCRIPT_DIR%" "!TARGET_PATH!\" /E /I /Q /Y > nul
    if !errorlevel! neq 0 (
        echo    ERROR: copy to !TARGET_PATH! failed
        exit /b 1
    )
    echo    Installed: !TARGET_PATH!
)

echo.
echo [2/3] Verifying
for /L %%i in (1,1,!TARGETS_COUNT!) do (
    set "TARGET_DIR=!TARGET_%%i!"
    if exist "!TARGET_DIR!\%SKILL_NAME%\SKILL.md" (
        echo    [OK] !TARGET_DIR!\%SKILL_NAME%\SKILL.md
    ) else (
        echo    [FAIL] !TARGET_DIR!\%SKILL_NAME%\SKILL.md
        exit /b 1
    )
)

if "%mode%"=="1" (
    echo.
    echo [3/3] Level 1 install complete.
    echo.
    echo Restart your AI agent, then just ask it to compute a birth chart.
    echo.
    pause
    exit /b 0
)

REM ====== Level 2: LightRAG ======
echo.
echo [3/5] Checking dependencies

where uv > nul 2>&1
if %errorlevel% neq 0 (
    echo    ERROR: uv is not installed.
    echo    Install first: powershell -c "irm https://astral.sh/uv/install.ps1 ^| iex"
    exit /b 1
)
echo    [OK] uv found

where python3.12 > nul 2>&1
if %errorlevel% neq 0 (
    where py > nul 2>&1
    if %errorlevel% neq 0 (
        echo    WARNING: Python 3.12 not found. knowledge-mcp needs 3.12.x
        echo    Install: uv python install 3.12
    )
)

echo.
echo [4/5] Installing knowledge-mcp (pinned 0.4.2, the version this package was verified against)
uv tool list 2>nul | findstr /C:"knowledge-mcp" > nul
if %errorlevel% neq 0 (
    uv tool install knowledge-mcp==0.4.2
    echo    [OK] knowledge-mcp installed
) else (
    echo    [OK] knowledge-mcp already present
)

echo.
echo [5/5] Injecting knowledge graph
echo.
echo NOTE: injection sends graph text to the LLM/embedding API you configured.
echo Make sure these exist first:
echo   %USERPROFILE%\knowledge-bases\.env         (LLM_API_KEY=...)
echo   %USERPROFILE%\knowledge-bases\config.yaml  (see core/rag-usage.md)
echo On Windows, if inject reports ImportError, set BAZI_KMCP_SITE to
echo   %%APPDATA%%\uv\tools\knowledge-mcp\Lib\site-packages
echo.
set "confirm="
set /p confirm="Config ready - start injection? [y/N]: "

if /i "%confirm%"=="y" (
    cd /d "%SCRIPT_DIR%\scripts"
    python inject_kg.py
    echo.
    echo Level 2 install complete.
    echo KB location: %USERPROFILE%\knowledge-bases\kbs\bazi-mingli
) else (
    echo Skipped injection. Run scripts\inject_kg.py later when ready.
)

pause
endlocal
