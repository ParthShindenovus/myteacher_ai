#!/bin/bash
# Quick Start Script for Educational Chatbot

set -e

echo "🚀 Educational Chatbot - Quick Start Setup"
echo "=========================================="
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env file with your configuration"
    echo ""
fi

# Check Python version
echo "🐍 Checking Python version..."
python3 --version
echo ""

# Install UV if not present
if ! command -v uv &> /dev/null; then
    echo "📦 Installing UV package manager..."
    pip install uv
    echo ""
fi

# Create virtual environment
echo "🔨 Setting up virtual environment..."
uv venv
source .venv/bin/activate
echo ""

# Install dependencies
echo "📚 Installing dependencies..."
uv pip install -e .
echo ""

# Check PostgreSQL
echo "🗄️  Checking PostgreSQL..."
if command -v psql &> /dev/null; then
    echo "✓ PostgreSQL is installed"
else
    echo "⚠️  PostgreSQL not found. Please install PostgreSQL 14+"
    echo "   Ubuntu/Debian: sudo apt-get install postgresql postgresql-contrib"
    echo "   macOS: brew install postgresql"
fi
echo ""

# Check Redis
echo "💾 Checking Redis..."
if command -v redis-cli &> /dev/null; then
    echo "✓ Redis is installed"
    if redis-cli ping &> /dev/null; then
        echo "✓ Redis is running"
    else
        echo "⚠️  Redis is not running. Starting Redis..."
        echo "   sudo systemctl start redis"
    fi
else
    echo "⚠️  Redis not found. Please install Redis"
    echo "   Ubuntu/Debian: sudo apt-get install redis-server"
    echo "   macOS: brew install redis"
fi
echo ""

# Check Ollama
echo "🤖 Checking Ollama..."
if command -v ollama &> /dev/null; then
    echo "✓ Ollama is installed"
    echo ""
    echo "📥 Required models (check if installed):"
    echo "   - qwen2.5:14b-instruct-q4_K_M"
    echo "   - nomic-embed-text"
    echo "   - qwen2.5:3b-instruct"
    echo "   - llama3.2:1b-instruct"
    echo ""
    echo "Current installed models:"
    ollama list
    echo ""
    echo "To install missing models, run:"
    echo "   ollama pull qwen2.5:14b-instruct-q4_K_M"
    echo "   ollama pull nomic-embed-text"
    echo "   ollama pull qwen2.5:3b-instruct"
    echo "   ollama pull llama3.2:1b-instruct"
else
    echo "⚠️  Ollama not found. Please install Ollama"
    echo "   curl -fsSL https://ollama.com/install.sh | sh"
fi
echo ""

# Setup database
echo "🗄️  Database setup..."
echo "Make sure you have:"
echo "1. Created PostgreSQL database: edubot_db"
echo "2. Created PostgreSQL user with permissions"
echo "3. Enabled pgvector extension"
echo ""
echo "Run these commands in PostgreSQL:"
echo "  CREATE DATABASE edubot_db;"
echo "  CREATE USER edubot WITH PASSWORD 'your_password';"
echo "  GRANT ALL PRIVILEGES ON DATABASE edubot_db TO edubot;"
echo "  \\c edubot_db"
echo "  CREATE EXTENSION vector;"
echo ""

read -p "Have you completed the database setup? (y/n) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Running database migrations..."
    alembic upgrade head
    echo "✓ Database initialized"
else
    echo "⚠️  Please complete database setup and run: alembic upgrade head"
fi
echo ""

echo "✅ Setup complete!"
echo ""
echo "🎯 Next steps:"
echo "1. Edit .env file with your configuration"
echo "2. Ensure all services are running (PostgreSQL, Redis, Ollama)"
echo "3. Run the application:"
echo "   python run.py"
echo "   or"
echo "   uvicorn app.main:app --reload"
echo ""
echo "📖 API Documentation will be available at:"
echo "   http://localhost:8000/docs"
echo ""
echo "🏥 Health check:"
echo "   curl http://localhost:8000/health"
echo ""
