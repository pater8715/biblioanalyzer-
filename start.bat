@echo off
title BiblioAnalyzer - Iniciando servicios...
color 0B

echo.
echo  =====================================================
echo   BiblioAnalyzer - Plataforma de Analisis Bibliometrico
echo  =====================================================
echo.

:: Directorio raiz del proyecto
cd /d "%~dp0"

:: Verificar Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python no encontrado. Instala Python 3.10+
    pause
    exit /b 1
)

:: ── Backend FastAPI ───────────────────────────────────────────────────────────
echo [1/2] Iniciando backend FastAPI en http://127.0.0.1:8001 ...
start "BiblioAnalyzer - Backend" cmd /k "cd /d %~dp0 && python -m uvicorn app.main:app --port 8001 --reload"

:: Esperar a que el backend levante
timeout /t 3 /nobreak >nul

:: ── Frontend Streamlit ────────────────────────────────────────────────────────
echo [2/2] Iniciando frontend Streamlit en http://localhost:8501 ...
start "BiblioAnalyzer - Frontend" cmd /k "cd /d %~dp0 && python -m streamlit run visualizations/streamlit_app.py"

echo.
echo  Servicios iniciados:
echo    Backend  ->  http://127.0.0.1:8001
echo    Frontend ->  http://localhost:8501
echo    Docs API ->  http://127.0.0.1:8001/docs
echo.
echo  Cierra las ventanas de terminal para detener los servicios.
echo.
pause
