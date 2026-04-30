#!/usr/bin/env bash
# Quick Start Script for MCMS Development
# Run this to get the project up and running

echo "🚀 Meezan Cargo Management System - Quick Start"
echo "================================================"
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

echo "✅ Docker found"

# Navigate to project directory
cd "$(dirname "$0")"

# Check if docker-compose.yml exists
if [ ! -f "docker-compose.yml" ]; then
    echo "❌ docker-compose.yml not found"
    exit 1
fi

echo "✅ Project structure verified"
echo ""

# Copy environment file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "📝 Setting up environment file..."
    cp .env.development .env
    echo "✅ Created .env from .env.development"
    echo "⚠️  Review .env and update values before production use"
else
    echo "✅ .env file already exists"
fi

echo ""
echo "🐳 Starting Docker containers..."
echo "(This may take a few minutes on first run)"
echo ""

# Start services
docker-compose up -d

if [ $? -ne 0 ]; then
    echo "❌ Failed to start Docker containers"
    exit 1
fi

echo "✅ Containers started"
echo ""

# Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 10

echo ""
echo "🗄️  Running database migrations..."
docker-compose exec -T web python manage.py migrate

if [ $? -ne 0 ]; then
    echo "⚠️  Migration warning (this might be expected on first run)"
fi

echo ""
echo "✨ MCMS Setup Complete!"
echo ""
echo "📋 Next steps:"
echo "1. Create a superuser:"
echo "   docker-compose exec web python manage.py createsuperuser"
echo ""
echo "2. Access the application:"
echo "   - Main app: http://localhost:80"
echo "   - Admin: http://localhost:80/admin"
echo "   - API docs: http://localhost:80/api/v1/schema/"
echo ""
echo "3. View logs:"
echo "   docker-compose logs -f web"
echo ""
echo "4. Stop services:"
echo "   docker-compose down"
echo ""
echo "📚 For more information, see README.md"
echo ""
