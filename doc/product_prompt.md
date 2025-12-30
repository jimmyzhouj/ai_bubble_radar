# AI Bubble Radar - Complete Implementation Prompt

## Project Overview

Build an **AI Bubble Radar** web application that monitors signals of a potential AI bubble burst. The application performs a two-stage scan workflow:
1. **Broad Scan**: Generate search keywords via LLM, then search for relevant news articles
2. **Deep Dive**: Analyze each article's strategic importance using LLM with URL extraction
3. **Probability Assessment**: Calculate bubble burst probability using hybrid rule-based + AI approach
4. **Store Each article**  add the log report to storage memory, with [url, content, news_date, store_date]. For each new search url, check if it is already in storage. If it is already analyzed, skip this URL for Deep Dive. Do not repeatly deep dive same URL.

---

## Technology Stack

- **Backend**: Python 3.11+, FastAPI
- **Frontend**: Vanilla HTML/CSS/JavaScript (no frameworks)
- **LLM API**: OpenAI SDK with custom base URL (`https://space.ai-builders.com/backend/v1`)
- **Search API**: Custom REST API at same base URL (`/v1/search/`)
- **Dependencies**: `fastapi`, `uvicorn`, `openai`, `httpx`, `python-dotenv`

---

## Project Structure

```
AI_Radar/
├── main.py                 # FastAPI application entry point
├── models.py               # Pydantic data models
├── logging_config.py       # Centralized logging configuration
├── requirements.txt        # Python dependencies
├── doc/
│   └── background.md       # Strategic monitoring criteria (internal context)
├── services/
│   ├── __init__.py
│   ├── llm_client.py       # LLM interactions (keyword generation, article analysis, synthesis)
│   ├── scanner.py          # Two-stage scan orchestration
│   └── search_client.py    # Search API client
└── static/
    ├── index.html          # Main HTML page
    ├── styles.css          # Dark-themed modern CSS
    └── app.js              # Frontend JavaScript
```

---

## API Endpoints

### POST `/run-scan`
Execute the complete two-stage scan workflow. Returns `ScanResult` JSON.

### GET `/`
Serve the main HTML page.

### Static files mounted at `/static`

---


## Core Implementation Details

### 1. Environment Configuration

Use `python-dotenv` to load `.env` file with:
```
SUPER_MIND_API_KEY=your_api_key_here
LOG_LEVEL=DEBUG  # Optional, defaults to DEBUG
```

### 2. LLM Client (`services/llm_client.py`)

Initialize OpenAI client with custom base URL:
```python
self.client = OpenAI(
    api_key=os.getenv("SUPER_MIND_API_KEY"),
    base_url="https://space.ai-builders.com/backend/v1"
)
self.model = "supermind-agent-v1"
```

### 3. Search Client (`services/search_client.py`)

**Endpoint**: `POST https://space.ai-builders.com/backend/v1/search/`


### 4. Scanner Orchestration (`services/scanner.py`)

**Workflow**:
1. Load `doc/background.md` as strategic context
2. **Stage 1**: Generate keywords → Search for articles
3. **Stage 2**: Analyze each article URL (limit to 15 articles)
4. **Final**: Calculate bubble probability



### 5. Logging Configuration (`logging_config.py`)

```python
def setup_logging():
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)-25s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    # Console handler to stdout
    # Root logger level from LOG_LEVEL env var (default: DEBUG)
    # Reduce noise: httpx/httpcore -> WARNING, openai -> INFO

def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"ai_bubble_radar.{name}")
```

---


## Background Document (`doc/background.md`)

**Purpose**: Internal strategic context provided to LLM for analysis.


## Running the Application

```bash
# Install dependencies
pip install -r requirements.txt

# Create .env file with API key
echo "SUPER_MIND_API_KEY=your_key_here" > .env

# Run development server
uvicorn main:app --host 0.0.0.0 --port 8008 --reload

# Or run directly
python main.py
```

Access at: `http://localhost:8008`
API docs at: `http://localhost:8008/docs`

---

## Key Implementation Notes

1. **LLM has URL extraction capability** - No need to fetch article content separately; the LLM model can read URLs directly
2. **Detailed logging** - Every step is logged with DEBUG level for troubleshooting
3. **Fallback handling** - All LLM calls have fallback responses if parsing fails
4. **Async design** - Scanner.run_scan() is async; LLM calls are sync (OpenAI SDK)
5. **Error handling** - HTTPExceptions with appropriate status codes (404, 500)
6. **UTF-8 encoding** - Explicitly specified when reading background.md
