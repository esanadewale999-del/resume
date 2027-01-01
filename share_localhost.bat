@echo off
title Share Localhost Publicly - Francis Esan CV Portal
echo ================================================================
echo   Creating Public HTTPS Link for Your Running Localhost (:5000)
echo ================================================================
echo   Make sure start_server.bat (or VS Code server) is running first!
echo.
ssh -o StrictHostKeyChecking=accept-new -R 80:127.0.0.1:5000 nokey@localhost.run
pause
