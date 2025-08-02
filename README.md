# Career Ladder - Temporal Agentic Workflow

[![Python 3.13](https://img.shields.io/badge/python-3.13-blue.svg)](https://www.python.org/downloads/)
[![Temporal](https://img.shields.io/badge/temporal-1.24.2-green.svg)](https://temporal.io/)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![Type checked: mypy](https://img.shields.io/badge/type%20checked-mypy-blue.svg)](https://github.com/python/mypy)
[![Test Coverage](https://img.shields.io/badge/coverage-80%25-brightgreen.svg)](https://pytest.org/)

A fun, interactive guessing game built with Temporal workflows where players try to guess a target job title within 2 minutes. Features LLM-powered contextual feedback and progressive hints powered by Google Gemini.

## 🎮 Game Flow

```mermaid
sequenceDiagram
    participant Client
    participant Temporal
    participant Workflow
    participant LLM Activity
    participant Worker

    Client->>Temporal: Start Workflow (target role)
    Temporal->>Worker: Schedule Workflow
    Worker->>Workflow: Execute CareerLadderWorkflow
    
    Note over Workflow: Start 2-minute timer
    
    loop Until correct or timeout
        Client->>Workflow: Signal: submit_guess
        Workflow->>LLM Activity: evaluate_guess
        LLM Activity->>LLM Activity: Check exact match
        
        alt Exact match
            LLM Activity-->>Workflow: Correct! 🎉
            Workflow-->>Client: Victory result
        else No match
            LLM Activity->>Gemini: Generate contextual feedback
            Gemini-->>LLM Activity: Feedback
            LLM Activity-->>Workflow: Feedback result
            Workflow-->>Client: Query: get_last_result
        end
        
        alt Every 3 attempts
            Workflow->>LLM Activity: generate_hint
            LLM Activity->>Gemini: Create progressive hint
            Gemini-->>LLM Activity: Hint
            LLM Activity-->>Workflow: Hint text
            Workflow-->>Client: Query: get_last_hint
        end
    end
    
    alt Timeout
        Workflow-->>Client: Time's up! Target was: X
    end
```

## 🚀 Getting Started

### Prerequisites

- **Python 3.13+** (install with [pyenv](https://github.com/pyenv/pyenv) or [asdf](https://asdf-vm.com/))
- **Docker & Docker Compose** (for Temporal)
- **uv** (modern Python package manager)
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```
- **Gemini API Key** (optional, but recommended for best experience)
  - Get one free at [Google AI Studio](https://makersuite.google.com/app/apikey)

### Quick Start

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/career-ladder.git
   cd career-ladder
   ```

2. **Set up Python environment with uv**
   ```bash
   # Create a virtual environment
   uv venv
   
   # Activate the virtual environment
   # On macOS/Linux:
   source .venv/bin/activate
   # On Windows:
   # .venv\Scripts\activate
   ```

3. **Set up environment variables**
   ```bash
   # Copy environment template
   cp .env.example .env
   
   # Edit .env and add your Gemini API key (optional)
   # Without it, the game falls back to simple feedback
   echo "GEMINI_API_KEY=your-key-here" >> .env
   ```

4. **Install dependencies**
   ```bash
   # Install all dependencies including dev tools
   uv sync --all-extras
   ```

5. **Set up pre-commit hooks** (recommended)
   ```bash
   ./scripts/setup-hooks.sh
   ```

6. **Start Temporal** (or use the all-in-one script)
   ```bash
   # Option 1: Start everything with one command
   ./scripts/start-dev-stack.sh
   
   # Option 2: Start manually
   docker-compose up -d
   
   # Verify Temporal is running
   curl http://localhost:8080  # Should see Temporal UI
   ```

7. **Run the worker** (Terminal 1)
   ```bash
   # With virtual environment activated:
   python -m career_ladder.worker
   
   # Or without activation:
   uv run python -m career_ladder.worker
   ```

8. **Play the game!** (Terminal 2)
   ```bash
   # With virtual environment activated:
   python -m career_ladder.client
   
   # Or without activation:
   uv run python -m career_ladder.client
   ```

## 📁 Project Structure

```
career-ladder/
├── src/career_ladder/
│   ├── activities/
│   │   └── llm_activities.py      # LLM-powered evaluation & hints
│   ├── workflows/
│   │   └── career_ladder_workflow.py  # Main game workflow
│   ├── __init__.py
│   ├── client.py                  # Interactive game client
│   ├── models.py                  # Pydantic data models
│   ├── settings.py                # Configuration management
│   └── worker.py                  # Temporal worker
├── tests/
│   ├── __init__.py
│   ├── test_activities.py         # Activity unit tests
│   └── test_workflow.py           # Workflow integration tests
├── scripts/
│   └── setup-hooks.sh            # Git hooks setup
├── .lefthook/                    # Git hooks scripts
├── docker-compose.yml            # Temporal services
├── lefthook.yml                  # Pre-commit configuration
├── pyproject.toml               # Project metadata & deps
├── .env.example                 # Environment template
├── .gitignore
└── README.md
```

## 🛠️ Development

### Virtual Environment Management

This project uses `uv` for fast Python package and environment management:

```bash
# Create a virtual environment
uv venv

# Activate the environment
source .venv/bin/activate  # macOS/Linux
# or
.venv\Scripts\activate     # Windows

# Install dependencies
uv sync                    # Install base dependencies
uv sync --all-extras       # Install with dev dependencies

# Deactivate when done
deactivate
```

**Note**: You can run commands without activating the venv by prefixing with `uv run`:
```bash
uv run python -m career_ladder.worker
uv run pytest
```

### Running Tests

```bash
# With virtual environment activated:
pytest -n auto

# Or using uv directly:
uv run pytest -n auto

# Run with coverage report
uv run pytest --cov=career_ladder --cov-report=html

# Run only fast tests
uv run pytest -m "not slow"

# Watch mode for TDD
uv run pytest-watch
```

### Code Quality

```bash
# With virtual environment activated:
ruff format
ruff check --fix
mypy src

# Or using uv directly:
uv run ruff format
uv run ruff check --fix
uv run mypy src

# Run all checks (same as pre-commit)
uv run lefthook run pre-commit
```

### Temporal UI

Access the Temporal Web UI at http://localhost:8080 to:
- Monitor running workflows
- View workflow history
- Debug workflow execution
- Inspect workflow state

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `TEMPORAL_ADDRESS` | Temporal server address | `localhost:7233` | No |
| `TEMPORAL_NAMESPACE` | Temporal namespace | `default` | No |
| `TASK_QUEUE` | Worker task queue name | `career-ladder-task-queue` | No |
| `GEMINI_API_KEY` | Google Gemini API key | None | No* |
| `LITELLM_MODEL` | LiteLLM model to use | `gemini/gemini-1.5-flash` | No |

*Without Gemini API key, falls back to simple feedback

### Workflow Configuration

In `CareerLadderWorkflowInput`:
- `target_role`: The job title to guess
- `time_limit_seconds`: Game duration (default: 120)

## 🐛 Troubleshooting

### Common Issues

#### 1. **Temporal Connection Error**
```
Failed to connect to Temporal server
```
**Solution**: Ensure Temporal is running:
```bash
docker-compose ps  # Check status
docker-compose up -d  # Start if needed
docker-compose logs temporal  # Check logs
```

#### 2. **LLM API Errors**
```
LLM error: API Error
```
**Solution**: 
- Check your Gemini API key in `.env`
- Verify internet connection
- Game will fall back to simple feedback

#### 3. **Import Errors**
```
ModuleNotFoundError: No module named 'career_ladder'
```
**Solution**: Ensure you've activated the virtual environment:
```bash
# Create and activate virtual environment
uv venv
source .venv/bin/activate  # On macOS/Linux

# Then sync dependencies
uv sync
```

#### 4. **Async Test Failures**
```
RuntimeError: There is no current event loop
```
**Solution**: Ensure pytest-asyncio is installed:
```bash
uv sync --all-extras
```

#### 5. **Pre-commit Hook Failures**
```
lefthook: command not found
```
**Solution**: Re-run setup:
```bash
./scripts/setup-hooks.sh
```

### Debug Mode

Enable detailed logging:
```bash
# Set log level
export TEMPORAL_LOG_LEVEL=debug

# Run with Python debugging
uv run python -m pdb -m career_ladder.worker
```

## 🧪 Testing Strategy

### Unit Tests
- All activities are tested with mocked LLM calls
- No external dependencies required
- Fast execution with pytest-xdist

### Integration Tests
- Workflow tests use Temporal's test environment
- Time-skipping for testing timeouts
- Full workflow lifecycle testing

### Running Specific Tests
```bash
# Test a specific file
uv run pytest tests/test_activities.py

# Test a specific function
uv run pytest tests/test_workflow.py::test_workflow_timeout

# Run tests matching a pattern
uv run pytest -k "llm"
```

## 📊 Monitoring

### Metrics to Track
- Workflow completion rate
- Average game duration
- Guess accuracy over time
- LLM API latency
- Worker performance

### Temporal Metrics
Temporal exposes Prometheus metrics at http://localhost:9090

## 🚢 Deployment

### Production Checklist

- [ ] Set secure Gemini API key
- [ ] Configure Temporal cluster
- [ ] Set up monitoring/alerting
- [ ] Configure log aggregation
- [ ] Set resource limits
- [ ] Enable Temporal encryption
- [ ] Set up backup strategy

### Docker Deployment

We use the official uv Docker images following [uv Docker best practices](https://docs.astral.sh/uv/guides/integration/docker/):

**Worker Dockerfile** (`Dockerfile.worker`):
```dockerfile
# syntax=docker/dockerfile:1.4
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev

COPY src/ src/
RUN uv sync --frozen --no-dev

CMD ["uv", "run", "python", "-m", "career_ladder.worker"]
```

**Client Dockerfile** (`Dockerfile.client`):
```dockerfile
# syntax=docker/dockerfile:1.4
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev

COPY src/ src/
RUN uv sync --frozen --no-dev

CMD ["uv", "run", "python", "-m", "career_ladder.client"]
```

Build and run:
```bash
# Build images
docker build -t career-ladder-worker -f Dockerfile.worker .
docker build -t career-ladder-client -f Dockerfile.client .

# Run with docker-compose
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes with tests
4. Ensure all checks pass
5. Submit a pull request

### Commit Convention
We use [Conventional Commits](https://www.conventionalcommits.org/):
```
feat(workflow): add difficulty levels
fix(activities): handle timeout gracefully
docs: update troubleshooting guide
test: add edge case coverage
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Temporal](https://temporal.io/) for the workflow engine
- [LiteLLM](https://github.com/BerriAI/litellm) for LLM abstraction
- [Google Gemini](https://gemini.google.com/) for AI capabilities
- [Ruff](https://github.com/astral-sh/ruff) for fast Python tooling
- [uv](https://github.com/astral-sh/uv) for blazing fast Python package management