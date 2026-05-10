import random
from typing import Dict, List, Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .utils import clean_text


class StudyAssistantModel:
    def __init__(self, rows: List[Dict[str, str]]):
        if not rows:
            raise ValueError("Dataset is empty. Add rows with question and answer.")

        self.rows = rows
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2))
        self.corpus = [f"{item['clean_question']} {item['clean_answer']}" for item in rows]
        self.doc_vectors = self.vectorizer.fit_transform(self.corpus)
        self.topics = sorted({item["topic"] for item in rows})

    def search(self, query: str) -> Dict:
        """Return the best dataset match with a confidence score."""
        top_matches = self.search_top_k(query=query, k=1)
        if not top_matches:
            return {
                "found": False,
                "confidence": 0.0,
                "message": "Please enter a valid question.",
            }

        best_item = top_matches[0]
        found = best_item["confidence"] >= 0.15
        return {
            "found": found,
            "confidence": best_item["confidence"],
            "topic": best_item["topic"],
            "question": best_item["question"],
            "answer": best_item["answer"],
        }

    def search_top_k(self, query: str, k: int = 3, min_confidence: float = 0.0) -> List[Dict]:
        """Return top-k ranked dataset matches for richer search results."""
        clean_query = clean_text(query)
        if not clean_query:
            return []

        query_vec = self.vectorizer.transform([clean_query])
        similarities = cosine_similarity(query_vec, self.doc_vectors)[0]
        top_indexes = np.argsort(similarities)[::-1][: max(1, k)]

        results = []
        for idx in top_indexes:
            score = round(float(similarities[idx]), 4)
            if score < min_confidence:
                continue
            row = self.rows[int(idx)]
            results.append(
                {
                    "confidence": score,
                    "topic": row["topic"],
                    "question": row["question"],
                    "answer": row["answer"],
                }
            )
        return results

    def explain(self, query: str, mode: str = "normal") -> Dict:
        """Return response text in selected explanation mode."""
        result = self.search(query)
        if not result.get("found"):
            fallback = self._fallback_explanation(query, mode)
            return {
                "answer": fallback,
                "confidence": result.get("confidence", 0.0),
                "topic": "General",
                "source_question": None,
                "from_dataset": False,
            }

        answer = self._format_answer(query, result["answer"], mode, result["topic"])
        return {
            "answer": answer,
            "confidence": result["confidence"],
            "topic": result["topic"],
            "source_question": result["question"],
            "from_dataset": True,
            "related_questions": self.related_questions(result["question"], result["topic"]),
        }

    def _format_answer(self, query: str, answer: str, mode: str, topic: str) -> str:
        mode = (mode or "normal").lower()
        launch = answer
        orbit = f"This connects to {topic} fundamentals and strengthens your long-term understanding."
        escape = "Turn this into one flashcard and one practice question to lock the idea."
        zero_g = f"If the question changes slightly, how would you answer '{query}' in your own words?"
        tip = self._antigravity_tip(topic)

        if mode == "eli5":
            launch = f"In very simple words: {answer}"
            orbit = "Connect it with one everyday example you already know."
            escape = "Teach it to a friend in 30 seconds."
            zero_g = "Can you explain what happens if this idea is removed?"
        if mode == "detailed":
            orbit = (
                f"This belongs to {topic}. Link definition, mechanism, and practical use so recall becomes easier."
            )
            escape = (
                "Build a concept map: definition -> why it matters -> common mistakes -> solved example."
            )
            zero_g = "Challenge: compare it with a similar concept and explain the difference without notes."

        return (
            "⚡ ANTIGRAVITY Response\n\n"
            "### Launch Phase\n"
            f"{launch}\n\n"
            "### Orbit Phase\n"
            f"{orbit}\n\n"
            "### Escape Velocity\n"
            f"{escape}\n\n"
            "### Zero-G Zone\n"
            f"{zero_g}\n\n"
            f"**Antigravity Tip:** {tip}"
        )

    def _fallback_explanation(self, query: str, mode: str) -> str:
        mode = (mode or "normal").lower()
        launch = (
            f"No exact dataset match for '{query}'. Start from first principles: key terms, meaning, and relationship."
        )
        orbit = "Connect the topic to one chapter you already understand."
        escape = "Use 15-5-1: 15 min study, 5 min recall, 1 min summary."
        zero_g = "Solve one tougher variation and explain your reasoning."

        if mode == "eli5":
            launch = "Let us keep it easy: split the concept into tiny pieces and learn one by one."
            orbit = "Think of one real-life example."
            escape = "Say the idea out loud in your own words."
            zero_g = "Can you explain it to a 10-year-old in two lines?"
        elif mode == "detailed":
            launch = f"No exact match for '{query}'. Build from definitions -> mechanism -> applications -> practice."
            orbit = "Bridge this topic with adjacent topics to improve retention and transfer."
            escape = "Create notes: concept, why, how, solved example, self-test."
            zero_g = "Attempt one unseen question and justify every step."

        return (
            "🚀 ANTIGRAVITY Guidance\n\n"
            "### Launch Phase\n"
            f"{launch}\n\n"
            "### Orbit Phase\n"
            f"{orbit}\n\n"
            "### Escape Velocity\n"
            f"{escape}\n\n"
            "### Zero-G Zone\n"
            f"{zero_g}\n\n"
            "**Antigravity Tip:** If you can teach it simply, you truly understand it."
        )

    def _antigravity_tip(self, topic: str) -> str:
        tips = {
            "Computer Science": "IDEAS: Input, Data flow, Edge cases, Algorithm, Space-time complexity.",
            "Mathematics": "R.U.N.: Read, Underline knowns, Normalize equations.",
            "Physics": "Draw first, then formula. Sketches prevent most mistakes.",
            "Biology": "Structure -> Function -> Process. This order boosts memory.",
            "Chemistry": "Track units every step. Units expose hidden errors fast.",
            "History": "Cause -> Event -> Impact timeline makes answers stronger.",
            "Literature": "Theme + evidence + interpretation wins high marks.",
            "Psychology": "Theory -> study -> real behavior is your best framework.",
            "Business": "Problem -> metric -> decision -> outcome keeps analysis sharp.",
            "Engineering": "Requirements -> constraints -> trade-offs -> validation.",
        }
        return tips.get(topic, "Use F.E.R.: First principles, Example, Recall drill.")

    def related_questions(self, source_question: str, topic: Optional[str], max_items: int = 3) -> List[str]:
        topic_rows = [row for row in self.rows if (not topic) or row["topic"].lower() == topic.lower()]
        candidates = [row["question"] for row in topic_rows if row["question"] != source_question]
        random.shuffle(candidates)
        return candidates[:max_items]

    def get_dataset_stats(self) -> Dict:
        topic_counts = {}
        for row in self.rows:
            topic_counts[row["topic"]] = topic_counts.get(row["topic"], 0) + 1
        return {
            "total_cards": len(self.rows),
            "topics_count": len(self.topics),
            "topic_distribution": topic_counts,
        }

    def generate_quiz(self, difficulty: str = "easy", topic: str = None, num_questions: int = 5) -> List[Dict]:
        """Generate MCQs from dataset rows."""
        difficulty = (difficulty or "easy").lower()
        num_questions = max(3, min(5, int(num_questions)))

        candidates = self.rows
        if topic:
            filtered = [row for row in self.rows if row["topic"].lower() == topic.lower()]
            if filtered:
                candidates = filtered

        sample_size = min(num_questions, len(candidates))
        selected = random.sample(candidates, sample_size)
        all_answers = [row["answer"] for row in self.rows]
        quiz = []

        for row in selected:
            correct = row["answer"]
            wrong_pool = [ans for ans in all_answers if ans != correct]
            wrong_count = min(3, len(wrong_pool))
            wrong_options = random.sample(wrong_pool, wrong_count) if wrong_count > 0 else []

            while len(wrong_options) < 3:
                wrong_options.append("None of the above")

            options = wrong_options + [correct]
            random.shuffle(options)

            question_text = row["question"]
            if difficulty == "easy":
                question_text = f"(Easy) {question_text}"
            elif difficulty == "medium":
                question_text = f"(Medium) {question_text}"
            else:
                question_text = f"(Hard) {question_text} (Choose the most accurate option.)"

            quiz.append(
                {
                    "topic": row["topic"],
                    "question": question_text,
                    "options": options,
                    "correct_answer": correct,
                }
            )

        return quiz
