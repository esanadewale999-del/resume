@echo off
title Trust Local HTTPS Root CA - Francis Esan CV Portal
echo ===============================================================
echo   Installing Local Root CA for Trusted HTTPS on This PC
echo ===============================================================
echo.
set "CA_PATH=%~dp0backend\certs\ca.pem"
if not exist "%CA_PATH%" (
    echo Generating TLS certificates first...
    cd /d "%~dp0backend"
    py -c "import ssl_utils; ssl_utils.ensure_ssl_cert()"
)

echo Adding Francis CV Local Root CA to your Windows Trusted Root Store...
certutil -user -addstore -f "Root" "%CA_PATH%"
echo.
echo Done! Restart your browser and open:
echo   https://localhost:5443/cv/esan-adewale-francis
echo   https://127.0.0.1:5443/cv/esan-adewale-francis
echo.
pause
