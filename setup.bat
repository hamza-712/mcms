@echo off
REM Quick Start Script for MCMS Development (Windows)
REM Run this to get the project up and running

setlocal enabledelayedexpansion

echo.
echo 🚀 Meezan Cargo Management System - Quick Start
echo ================================================
echo.

REM Check if Docker is installed
docker --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Docker is not installed. Please install Docker Desktop first.
    pause
    exit /b 1
)

echo ✅ Docker found

REM Check if docker-compose.yml exists
if not exist "docker-compose.yml" (
    echo ❌ docker-compose.yml not found
    pause
    exit /b 1
)

echo ✅ Project structure verified
echo.

REM Copy environment file if it doesn't exist
if not exist ".env" (
    echo 📝 Setting up environment file...
    copy .env.development .env >nul
    echo ✅ Created .env from .env.development
    echo ⚠️  Review .env and update values before production use
) else (
    echo ✅ .env file already exists
)

echo.
echo 🐳 Starting Docker containers...
echo (This may take a few minutes on first run)
echo.

REM Start services
docker-compose up -d

if errorlevel 1 (
    echo ❌ Failed to start Docker containers
    pause
    exit /b 1
)

echo ✅ Containers started
echo.

REM Wait for services to be ready
echo ⏳ Waiting for services to be ready...
timeout /t 10 /nobreak

echo.
echo 🗄️  Running database migrations...
docker-compose exec -T web python manage.py migrate

if errorlevel 1 (
    echo ⚠️  Migration warning (this might be expected on first run)
)

echo.
echo ✨ MCMS Setup Complete!
echo.
echo 📋 Next steps:
echo 1. Create a superuser:
echo    docker-compose exec web python manage.py createsuperuser
echo.
echo 2. Access the application:
echo    - Main app: http://localhost:80
echo    - Admin: http://localhost:80/admin
echo    - API docs: http://localhost:80/api/v1/schema/
echo.
echo 3. View logs:
echo    docker-compose logs -f web
echo.
echo 4. Stop services:
echo    docker-compose down
echo.
echo 📚 For more information, see README.md
echo.

pause
