# Educational Chatbot - Quick Reference Guide

## 📁 Project Files Created (31 files)

### Core Application Files
- `app/main.py` - FastAPI application entry point
- `app/core/config.py` - Configuration management
- `app/models/database.py` - SQLAlchemy database models
- `app/models/schemas.py` - Pydantic request/response schemas
- `app/db/session.py` - Database session management
- `app/db/redis_client.py` - Redis client with caching operations
- `app/services/chatbot_service.py` - Main chatbot orchestration logic
- `app/services/ollama_service.py` - LLM integration service
- `app/api/routes.py` - API endpoint definitions
- `app/api/health.py` - Health check endpoint

### Configuration & Setup
- `.env.example` - Environment variables template
- `pyproject.toml` - UV package manager configuration
- `alembic.ini` - Database migration configuration
- `docker-compose.yml` - Docker services orchestration
- `Dockerfile` - Container image definition
- `.gitignore` - Git ignore rules

### Database Migrations
- `alembic/env.py` - Alembic environment setup
- `alembic/versions/001_initial_migration.py` - Initial schema

### Scripts & Tests
- `run.py` - Development server script
- `setup.sh` - Quick setup automation script
- `tests/test_api.py` - API tests

### Documentation
- `README.md` - Complete project documentation
- `PROJECT_SUMMARY.md` - Implementation details
- `educational_chatbot_architecture.md` - Architecture document (in parent directory)

## 🚀 Quick Start (5 Steps)

### Step 1: Prerequisites Installation
```bash
# Install PostgreSQL
sudo apt-get install postgresql postgresql-contrib

# Install Redis
sudo apt-get install redis-server

# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Install UV package manager
pip install uv
```

### Step 2: Setup Project
```bash
cd edu_chatbot

# Run automated setup
chmod +x setup.sh
./setup.sh

# Or manually:
uv venv
source .venv/bin/activate
uv pip install -e .
```

### Step 3: Configure Environment
```bash
# Copy environment template
cp .env.example .env

# Edit with your settings (REQUIRED)
nano .env
```

**Minimum Required Changes in .env:**
```bash
POSTGRES_PASSWORD=your_secure_password
DATABASE_URL=postgresql+asyncpg://edubot:your_password@localhost:5432/edubot_db
```

### Step 4: Setup Database
```bash
# Create database
sudo -u postgres psql
CREATE DATABASE edubot_db;
CREATE USER edubot WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE edubot_db TO edubot;
\c edubot_db
CREATE EXTENSION vector;
\q

# Run migrations
alembic upgrade head
```

### Step 5: Download Models & Run
```bash
# Download Ollama models (one-time, ~20GB total)
ollama pull qwen2.5:14b-instruct-q4_K_M
ollama pull nomic-embed-text  
ollama pull qwen2.5:3b-instruct
ollama pull llama3.2:1b-instruct

# Start the server
python run.py

# Or with auto-reload
uvicorn app.main:app --reload
```

## 🧪 Testing the API

### Health Check
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "database": "healthy",
  "redis": "healthy",
  "ollama": "healthy",
  "timestamp": "2026-01-28T..."
}
```

### Ask Your First Question
```bash
curl -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "student_001",
    "content": "What is the Pythagorean theorem?"
  }'
```

### Stream Response (Better UX)
```bash
curl -N http://localhost:8000/api/v1/query/stream \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "student_001", 
    "content": "Explain photosynthesis step by step"
  }'
```

## 📚 API Endpoints Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Root - API info |
| GET | `/health` | System health check |
| GET | `/docs` | Interactive API documentation |
| POST | `/api/v1/query` | Ask question (synchronous) |
| POST | `/api/v1/query/stream` | Ask question (streaming) |
| GET | `/api/v1/session/{id}` | Get session history |
| GET | `/api/v1/user/{id}/sessions` | Get user's sessions |
| GET | `/api/v1/user/{id}/profile` | Get user profile |
| DELETE | `/api/v1/session/{id}` | Delete session |

## 🐳 Docker Quick Start

```bash
# Start all services (PostgreSQL, Redis, API)
docker-compose up -d

# View logs
docker-compose logs -f api

# Stop all services
docker-compose down

# Rebuild after code changes
docker-compose up -d --build
```

## 🔧 Common Commands

### Development
```bash
# Run with auto-reload
uvicorn app.main:app --reload

# Run on different port
uvicorn app.main:app --port 8080

# Run tests
pytest tests/ -v

# Format code
black app/

# Check code quality
ruff check app/
```

### Database
```bash
# Create new migration
alembic revision --autogenerate -m "add new field"

# Apply migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1

# Check current version
alembic current
```

### Monitoring
```bash
# Watch Redis commands
redis-cli monitor

# Check PostgreSQL connections
psql -U edubot -d edubot_db -c "SELECT count(*) FROM pg_stat_activity;"

# Monitor GPU usage
nvidia-smi -l 1

# Check Ollama models
ollama list
```

## 🎯 Key Features Usage

### Conversation History
```bash
# Get session with all messages
curl http://localhost:8000/api/v1/session/SESSION_ID_HERE
```

### User Learning Profile
```bash
# View student's learning patterns
curl http://localhost:8000/api/v1/user/student_001/profile
```

### Semantic Search
The system automatically finds relevant past conversations using vector similarity. No special API call needed - it happens behind the scenes!

## ⚙️ Configuration Tuning

### Performance Settings (.env)
```bash
# Handle more concurrent users
CONCURRENT_REQUEST_LIMIT=50

# Adjust memory usage
RECENT_MESSAGES_COUNT=15
RELEVANT_HISTORY_COUNT=5

# Cache duration
HOT_STORAGE_TTL=86400  # 24 hours
CACHE_USER_PROFILE_TTL=43200  # 12 hours

# Database pool
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=100
```

### Model Selection
```bash
# Faster but less capable
OLLAMA_MAIN_MODEL=llama3.1:8b-instruct

# Better quality but slower
OLLAMA_MAIN_MODEL=qwen2.5:14b-instruct

# For limited VRAM
OLLAMA_MAIN_MODEL=mistral:7b-instruct
```

## 🐛 Troubleshooting Quick Fixes

### "Database connection failed"
```bash
# Check PostgreSQL is running
sudo systemctl status postgresql
sudo systemctl start postgresql

# Test connection
psql -U edubot -d edubot_db
```

### "Redis connection failed"
```bash
# Check Redis is running
sudo systemctl status redis
sudo systemctl start redis

# Test connection
redis-cli ping
```

### "Ollama model not found"
```bash
# List installed models
ollama list

# Pull missing model
ollama pull qwen2.5:14b-instruct-q4_K_M
```

### "Out of VRAM"
```bash
# Use smaller models
ollama pull mistral:7b-instruct

# Or use quantized versions
ollama pull qwen2.5:14b-instruct-q4_K_M  # Already quantized
```

### "Slow responses (>1000ms)"
```bash
# Check Redis cache hits
redis-cli info stats | grep keyspace

# Check database indexes
psql -U edubot -d edubot_db -c "SELECT schemaname, tablename, indexname FROM pg_indexes WHERE tablename = 'messages';"

# Monitor query times in logs
grep "Total time" logs/app.log
```

## 📊 Project Statistics

- **Total Files**: 31
- **Lines of Code**: ~3,500+
- **API Endpoints**: 9
- **Database Tables**: 3
- **External Services**: 3 (PostgreSQL, Redis, Ollama)
- **Dependencies**: 20+ packages
- **Models Used**: 4 specialized models

## 🎓 Learning Path

1. **Start Here**: `README.md` - Full documentation
2. **Architecture**: `educational_chatbot_architecture.md` - System design
3. **Implementation**: `PROJECT_SUMMARY.md` - Code details
4. **Code**: `app/services/chatbot_service.py` - Core logic
5. **API**: Visit `http://localhost:8000/docs` - Interactive docs

## 💡 Pro Tips

1. **Use streaming** for better UX - users see responses immediately
2. **Monitor latency** - aim for <800ms total time
3. **Cache aggressively** - Redis is your friend
4. **Vector indexes** matter - rebuild if queries slow down
5. **Background tasks** - don't block user responses
6. **Test with real students** - refine prompts based on feedback

## 🔗 Next Steps

1. ✅ Setup complete - API running
2. 📝 Customize system prompts in `chatbot_service.py`
3. 🎨 Build a frontend (React, Vue, or simple HTML)
4. 📊 Add monitoring (Prometheus + Grafana)
5. 🚀 Deploy to production
6. 📈 Analyze usage patterns
7. 🎯 Fine-tune models on your curriculum

---

**Need Help?**
- Check `README.md` for detailed docs
- Review `PROJECT_SUMMARY.md` for architecture
- API docs at `http://localhost:8000/docs`
- Test with health endpoint: `curl http://localhost:8000/health`

**Ready to Go!** 🎉
Your educational chatbot is built and ready to help students learn!