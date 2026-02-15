# Product Launch Intelligence System

A multi-agent autonomous AI platform that analyzes market dynamics, consumer sentiment, competitor behavior, and forecasting signals to generate optimized product launch strategies.

## Overview

The Product Launch Intelligence System employs five specialized agents working in orchestration:

- **Market Intelligence Agent**: Scrapes market data and competitor intelligence
- **Consumer Insight Agent**: Performs sentiment analysis and consumer behavior analysis
- **Forecasting Agent**: Provides demand prediction and risk assessment
- **Strategy Planning Agent**: Aggregates intelligence and generates launch strategies
- **Reflection Agent**: Validates strategy consistency and detects contradictions

## Architecture

```
User Interface (React) → FastAPI Backend → Agent Orchestrator (LangGraph)
                                          ↓
                    [Market Intelligence | Consumer Insight | Forecasting]
                                          ↓
                                  Strategy Planning
                                          ↓
                                     Reflection
                                          ↓
                                  PostgreSQL + FAISS + Redis
```

## Technology Stack

- **Backend**: Python 3.11+, FastAPI, LangGraph
- **ML/AI**: HuggingFace Transformers, Prophet, BERTopic, spaCy
- **Data**: PostgreSQL, FAISS, Redis
- **Frontend**: React 18+, TypeScript, Recharts
- **DevOps**: Docker, Docker Compose, pytest

## Quick Start

### Prerequisites

- Python 3.11+
- Docker and Docker Compose
- 8GB+ RAM recommended

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd product-launch-intelligence
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

4. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your API keys and configuration
```

5. Start services with Docker Compose:
```bash
docker-compose up -d
```

6. Run database migrations:
```bash
alembic upgrade head
```

7. Start the API server:
```bash
uvicorn api.main:app --reload
```

The API will be available at `http://localhost:8000`
API documentation at `http://localhost:8000/docs`

## Project Structure

```
product-launch-intelligence/
├── agents/              # Agent implementations
├── api/                 # FastAPI application and routes
├── frontend/            # React dashboard
├── models/              # Database models and schemas
├── services/            # Business logic and orchestration
├── scripts/             # Utility scripts
├── tests/               # Test suite
├── docker-compose.yml   # Docker services configuration
├── Dockerfile           # Container image definition
├── requirements.txt     # Python dependencies
└── pytest.ini          # Test configuration
```

## Testing

Run the test suite:
```bash
pytest
```

Run with coverage:
```bash
pytest --cov=. --cov-report=html
```

## Development

### Code Quality

Format code:
```bash
black .
```

Lint code:
```bash
flake8 .
```

Type checking:
```bash
mypy .
```

## API Usage

### Generate Strategy

```bash
curl -X POST http://localhost:8000/api/v1/strategies \
  -H "Content-Type: application/json" \
  -d '{
    "product_category": "Smart Home Devices",
    "target_market": "North America",
    "budget_range": {"min": 100000, "max": 500000}
  }'
```

### Check Task Status

```bash
curl http://localhost:8000/api/v1/tasks/{task_id}
```

### Retrieve Strategy

```bash
curl http://localhost:8000/api/v1/strategies/{strategy_id}
```

## Configuration

All configuration is managed through environment variables. See `.env.example` for available options.

Key configurations:
- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string
- `NEWSAPI_KEY`: NewsAPI key for market data
- `OPENAI_API_KEY`: OpenAI key for summary generation

## License

[Add your license here]

## Contributing

[Add contribution guidelines here]

## Support

[Add support information here]
