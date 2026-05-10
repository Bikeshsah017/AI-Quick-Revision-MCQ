import json
import os
import re
from typing import Dict, List

import pandas as pd
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS


def clean_text(text: str) -> str:
    """Clean text for indexing and similarity search."""
    if not isinstance(text, str):
        text = "" if text is None else str(text)

    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    tokens = [tok for tok in text.split() if tok and tok not in ENGLISH_STOP_WORDS]
    return " ".join(tokens)


def _normalize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize column names and guarantee required fields."""
    df.columns = [col.strip().lower() for col in df.columns]

    # Try to map common column aliases.
    col_map = {}
    if "question" not in df.columns:
        for candidate in ["prompt", "query", "q", "title"]:
            if candidate in df.columns:
                col_map[candidate] = "question"
                break
    if "answer" not in df.columns:
        for candidate in ["response", "a", "content", "explanation"]:
            if candidate in df.columns:
                col_map[candidate] = "answer"
                break
    if "topic" not in df.columns:
        for candidate in ["subject", "category", "domain", "chapter"]:
            if candidate in df.columns:
                col_map[candidate] = "topic"
                break

    if col_map:
        df = df.rename(columns=col_map)

    if "question" not in df.columns or "answer" not in df.columns:
        raise ValueError("Dataset must contain at least 'question' and 'answer' fields.")

    if "topic" not in df.columns:
        df["topic"] = "General"

    df = df[["question", "answer", "topic"]].copy()
    df["question"] = df["question"].fillna("").astype(str)
    df["answer"] = df["answer"].fillna("").astype(str)
    df["topic"] = df["topic"].fillna("General").astype(str)

    # Filter empty rows.
    df = df[(df["question"].str.strip() != "") & (df["answer"].str.strip() != "")]
    return df.reset_index(drop=True)


def load_dataset(dataset_path: str) -> List[Dict[str, str]]:
    """Load dataset from CSV or JSON and return normalized rows."""
    if not os.path.exists(dataset_path):
        raise FileNotFoundError(f"Dataset not found at: {dataset_path}")

    _, ext = os.path.splitext(dataset_path.lower())
    if ext == ".csv":
        df = pd.read_csv(dataset_path)
    elif ext == ".json":
        with open(dataset_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        df = pd.DataFrame(data)
    else:
        raise ValueError("Supported dataset formats are .csv and .json")

    df = _normalize_dataframe(df)
    rows = df.to_dict(orient="records")

    for row in rows:
        row["clean_question"] = clean_text(row["question"])
        row["clean_answer"] = clean_text(row["answer"])

    return rows
