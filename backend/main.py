import os
import sqlite3
from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .model import StudyAssistantModel
from .utils import load_dataset


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATASET_PATH = os.path.abspath(os.path.join(BASE_DIR, "..", "data", "dataset.csv"))
DATASET_PATH = os.getenv("DATASET_PATH", DEFAULT_DATASET_PATH)
DB_PATH = os.path.abspath(os.path.join(BASE_DIR, "..", "data", "study_assistant.db"))

dataset_rows = load_dataset(DATASET_PATH)
assistant_model = StudyAssistantModel(dataset_rows)

app = FastAPI(title="AI Study Assistant", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_conn() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def init_db():
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            query TEXT NOT NULL,
            mode TEXT NOT NULL,
            topic TEXT,
            confidence REAL,
            answer TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS quiz_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            difficulty TEXT NOT NULL,
            topic TEXT,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL,
            percentage REAL NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1)
    mode: str = Field(default="normal", description="normal | eli5 | detailed")


class QuizRequest(BaseModel):
    difficulty: str = Field(default="easy", description="easy | medium | hard")
    topic: Optional[str] = None
    num_questions: int = Field(default=5, ge=3, le=5)


class QuizResultRequest(BaseModel):
    difficulty: str
    topic: Optional[str] = None
    score: int = Field(..., ge=0)
    total: int = Field(..., ge=1)


@app.on_event("startup")
def startup():
    init_db()


@app.get("/health")
def health():
    return {
        "status": "ok",
        "dataset_rows": len(dataset_rows),
        "topics": assistant_model.topics,
        "database": DB_PATH,
    }


@app.post("/chat")
def chat(req: ChatRequest):
    result = assistant_model.explain(req.query, req.mode)
    conn = get_conn()
    conn.execute(
        """
        INSERT INTO chat_history (query, mode, topic, confidence, answer, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            req.query,
            req.mode,
            result["topic"],
            result["confidence"],
            result["answer"],
            datetime.utcnow().isoformat(),
        ),
    )
    conn.commit()
    conn.close()
    return {
        "query": req.query,
        "mode": req.mode,
        "answer": result["answer"],
        "confidence": result["confidence"],
        "topic": result["topic"],
        "from_dataset": result["from_dataset"],
        "source_question": result["source_question"],
        "related_questions": result.get("related_questions", []),
    }


@app.post("/search")
def search(req: ChatRequest):
    best_match = assistant_model.search(req.query)
    top_matches = assistant_model.search_top_k(req.query, k=3, min_confidence=0.05)
    return {"best_match": best_match, "top_matches": top_matches}


@app.post("/quiz")
def quiz(req: QuizRequest):
    questions = assistant_model.generate_quiz(req.difficulty, req.topic, req.num_questions)
    return {
        "difficulty": req.difficulty,
        "topic": req.topic,
        "total_questions": len(questions),
        "questions": questions,
    }


@app.post("/quiz/result")
def save_quiz_result(req: QuizResultRequest):
    percentage = round((req.score / req.total) * 100, 2)
    conn = get_conn()
    conn.execute(
        """
        INSERT INTO quiz_history (difficulty, topic, score, total, percentage, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            req.difficulty,
            req.topic,
            req.score,
            req.total,
            percentage,
            datetime.utcnow().isoformat(),
        ),
    )
    conn.commit()
    conn.close()
    return {"saved": True, "percentage": percentage}


@app.get("/analytics")
def analytics():
    conn = get_conn()
    chat_count = conn.execute("SELECT COUNT(*) FROM chat_history").fetchone()[0]
    quiz_count = conn.execute("SELECT COUNT(*) FROM quiz_history").fetchone()[0]
    avg_percentage = conn.execute("SELECT AVG(percentage) FROM quiz_history").fetchone()[0]
    recent_quiz = conn.execute(
        """
        SELECT difficulty, topic, score, total, percentage, created_at
        FROM quiz_history
        ORDER BY id DESC
        LIMIT 5
        """
    ).fetchall()
    conn.close()

    recent = [
        {
            "difficulty": row[0],
            "topic": row[1],
            "score": row[2],
            "total": row[3],
            "percentage": row[4],
            "created_at": row[5],
        }
        for row in recent_quiz
    ]

    return {
        "chat_questions_asked": chat_count,
        "quizzes_attempted": quiz_count,
        "average_quiz_percentage": round(float(avg_percentage), 2) if avg_percentage is not None else 0.0,
        "dataset_stats": assistant_model.get_dataset_stats(),
        "recent_quizzes": recent,
    }


@app.get("/topics")
def topics() -> List[str]:
    return assistant_model.topics
