@echo off
:: Autora: Miriam Garcia Sollo
echo ========================================================
echo CONFIGURANDO TAREA AUTOMATICA PARA RESUMEN DE CORREOS
echo Autora: Miriam Garcia Sollo
echo ========================================================

:: Ruta absoluta a la carpeta del proyecto y al script de Python
set "PROJECT_DIR=%~dp0"
set "SCRIPT_PATH=%PROJECT_DIR%resumen_correos.py"

:: Ruta al ejecutable de Python (usa el del sistema)
set "PYTHON_PATH=python"

:: Comprobamos que Python esta instalado y accesible
where %PYTHON_PATH% >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] No se encontro Python en el PATH del sistema.
    echo Instala Python desde https://www.python.org/downloads/ y marca "Add to PATH".
    pause
    exit /b 1
)

:: Comprobamos que existe el archivo .env con las credenciales
if not exist "%PROJECT_DIR%.env" (
    echo [AVISO] No se encontro el archivo .env en esta carpeta.
    echo Copia .env.example como .env y rellena tus credenciales antes de continuar.
    pause
)

:: Crea la tarea en el programador de Windows
:: /tn: Nombre de la tarea
:: /tr: El comando a ejecutar (Python + la ruta del script), con el directorio de trabajo correcto
:: /sc: Frecuencia (daily = diariamente)
:: /st: Hora de inicio (09:00)
:: /ru: Usuario bajo el cual se ejecuta (necesario para permisos)
:: /f: Forzar si ya existe

schtasks /create /tn "ResumenCorreosDiario" /tr "cmd /c cd /d \"%PROJECT_DIR%\" && \"%PYTHON_PATH%\" \"%SCRIPT_PATH%\"" /sc daily /st 09:00 /ru "%USERNAME%" /f

echo.
if %errorlevel% equ 0 (
    echo [EXITO] Tarea programada correctamente.
    echo El resumen se ejecutara todos los dias a las 09:00 AM.
    echo Puedes verla/editarla en el "Programador de tareas" de Windows.
) else (
    echo [ERROR] Hubo un problema al programar la tarea.
)
echo.
pause
