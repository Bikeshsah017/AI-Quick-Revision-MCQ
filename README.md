# AI-Quick-Revision-MCQ

ANTIGRAVITY / AI Study Assistant — a beginner-friendly full-stack study app built with:

- **Backend:** Python + FastAPI
- **Frontend:** HTML, CSS, JavaScript
- **NLP Search:** TF-IDF + cosine similarity (scikit-learn)
- **Data Storage:** CSV/JSON dataset

## Features

1. **Chatbot**
   - Accepts user question
   - Retrieves best match from dataset
   - Returns confidence score
   - Supports explanation modes:
     - `normal`
     - `eli5`
     - `detailed`

2. **Smart Search**
   - Text cleaning and preprocessing
   - TF-IDF vectorization
   - Cosine similarity ranking
   - Best match + confidence output

3. **Quiz Generator**
   - Generates `3-5` MCQs
   - 4 options each
   - Correct answer included
   - Difficulty levels: `easy`, `medium`, `hard`
   - Optional topic filtering

4. **Progress and Analytics**
   - Tracks chat and quiz activity in SQLite
   - Shows recent quiz attempts
   - Displays average score and dataset coverage

## Project Structure

```text
AI Study Assistance/
├── backend/
│   ├── main.py
│   ├── model.py
│   └── utils.py
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
├── data/
│   └── dataset.csv
├── requirements.txt
└── README.md
```

## Dataset Format

The dataset must include:

- `question`
- `answer`
- `topic` (optional, defaults to `General`)

Example CSV row:

```csv
question,answer,topic
What is photosynthesis?,Process used by plants to make food,Biology
```

You can replace `data/dataset.csv` with your own dataset.

## Installation

1. Open terminal in project root.
2. Create and activate virtual environment:

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
pip install -r requirements.txt
```

## Run Backend

```powershell
uvicorn backend.main:app --reload
```

Backend runs at: `http://127.0.0.1:8000`

## Run Frontend

Open `frontend/index.html` directly, or serve it using:

```powershell
python -m http.server 5500
```

Then open:

- `http://127.0.0.1:5500/frontend/index.html` (if served from project root)

## API Endpoints

- `GET /health` -> health + topics + dataset size
- `POST /chat` -> chatbot response
- `POST /search` -> best match with confidence
- `POST /quiz` -> generated quiz
- `POST /quiz/result` -> save quiz result history
- `GET /topics` -> all available topics
- `GET /analytics` -> usage + performance analytics

## Example Requests

### Chat

```json
{
  "query": "What is osmosis?",
  "mode": "normal"
}
```

### Quiz

```json
{
  "difficulty": "medium",
  "topic": "Biology",
  "num_questions": 5
}
```

## Bonus Feature Ideas

- Voice input/output using Web Speech API
- Login and user profiles
- Quiz history in SQLite
- Progress charts with simple analytics

## Notes

- If your dataset columns differ, `backend/utils.py` attempts to auto-map common aliases.
- If there is no strong match for a query, chatbot returns a helpful fallback explanation.
