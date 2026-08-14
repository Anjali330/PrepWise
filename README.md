# PrepWise — Syllabus Gap Agent

An AI-powered learning-gap detection tool for college students. PrepWise analyzes your syllabus against your current preparation, identifies knowledge gaps, ranks topics by priority, and generates a personalized day-by-day study plan.

## How It Works

1. Enter your syllabus topics and describe what you currently know
2. Optionally rate your confidence per topic (high / medium / low / none)
3. A pretrained Sentence Transformer model computes semantic similarity between each topic and your knowledge statement
4. Topics are classified as **Covered**, **Partial**, or **Gap** based on similarity scores and confidence
5. An overall coverage percentage is calculated
6. Google Gemini generates a personalized study plan based on your gaps and exam date
7. An AI assistant answers follow-up questions about your preparation

## Tech Stack

**Backend**
- FastAPI (Python)
- Sentence Transformers — `all-MiniLM-L6-v2` for semantic similarity (Deep Learning component)
- Google Gemini 1.5 Flash — study plan generation and AI chat
- python-dotenv for environment configuration

**Frontend**
- React 18 with Vite
- Axios for API calls
- Lucide React for icons

## Project Structure

```
prep-wise/
├── main.py              # FastAPI routes
├── gap_analyzer.py      # Sentence Transformer similarity + gap classification
├── gemini_service.py    # Gemini study plan and chat integration
├── state.py             # Session state
├── requirements.txt
├── .env.example
└── frontend/
    ├── src/
    │   ├── App.jsx      # React app (4 tabs)
    │   ├── main.jsx     # Entry point
    │   └── index.css    # Styles
    ├── index.html
    ├── vite.config.js
    └── package.json
```

## Setup

### Requirements

- Python 3.9 or higher
- Node.js 18 or higher
- A Google Gemini API key — get one free at https://aistudio.google.com/app/apikey

### Backend

```bash
cd prep-wise

# Create and activate virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and set: GEMINI_API_KEY=your_key_here

# Start the server
uvicorn main:app --reload --port 8000
```

The first run downloads the `all-MiniLM-L6-v2` model (~90 MB) from HuggingFace automatically. Subsequent runs use the local cache.

### Frontend

```bash
cd prep-wise/frontend

npm install
npm start
```

### Access

| Service | URL |
|---|---|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| API docs (Swagger) | http://localhost:8000/docs |

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/start` | Create a new session |
| POST | `/analyze` | Run gap analysis on syllabus + knowledge text |
| POST | `/study-plan` | Generate a Gemini-powered day-by-day study plan |
| POST | `/chat` | Ask the AI assistant a question |
| POST | `/update-progress` | Manually update a topic's status |
| GET | `/health` | Health check |

### Example — `/analyze` request

```json
{
  "session_id": "...",
  "subject": "Deep Learning",
  "topics": ["Neural Networks", "CNN", "RNN", "LSTM", "GANs"],
  "knowledge_text": "I know Neural Networks and CNN well. I have basic RNN knowledge. I haven't studied LSTM or GANs.",
  "confidence_map": {
    "Neural Networks": "high",
    "CNN": "high",
    "RNN": "medium",
    "LSTM": "none",
    "GANs": "none"
  },
  "exam_date": "2025-08-01",
  "daily_hours": 3
}
```

### Example — `/analyze` response

```json
{
  "coverage_percentage": 35.0,
  "covered": [{"topic": "Neural Networks", ...}, {"topic": "CNN", ...}],
  "partial": [{"topic": "RNN", ...}],
  "gaps": [{"topic": "LSTM", ...}, {"topic": "GANs", ...}],
  "priority": ["LSTM", "GANs", "RNN"],
  "analysis": [...]
}
```

## Deep Learning Component

The core of PrepWise is `gap_analyzer.py`, which uses a pretrained transformer model for semantic similarity:

- **Model**: `sentence-transformers/all-MiniLM-L6-v2` (6-layer BERT, 22M parameters)
- **Input**: Syllabus topic strings + student knowledge sentences
- **Process**: Both are encoded into 384-dimensional embeddings; cosine similarity is computed between each topic and every knowledge sentence
- **Output**: A similarity score (0–1) per topic, combined with stated confidence to classify as covered / partial / gap

This means "convolutional neural networks" correctly matches "CNN" (~0.78 similarity) even though the words differ — something keyword matching cannot do.

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `GEMINI_API_KEY` | Yes (for study plan + chat) | Google Gemini API key |

The gap analysis works without a Gemini key. Study plan generation and AI chat fall back to a basic rule-based response if the key is missing or invalid.

## License

MIT
