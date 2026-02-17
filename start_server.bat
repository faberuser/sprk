@echo off
REM Start SPRK Server Emulator with LAN configuration
REM This allows clients on other machines to connect

echo Starting SPRK Server Emulator...
echo Server will be accessible at: 192.168.1.96:8080
echo.

REM Set environment variables
set SERVER_HOST=192.168.1.96:8080
set SERVER_NAME=Server Emulator
set RUST_LOG=info,tower_http=debug

REM Change to the project directory
cd /d "%~dp0"

REM Start the server
cargo run --release

pause
