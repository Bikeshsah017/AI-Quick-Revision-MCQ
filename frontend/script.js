const API_BASE = "http://127.0.0.1:8000";

const generateQuizBtn = document.getElementById("generateQuizBtn");
const difficultySelect = document.getElementById("difficulty");
const topicSelect = document.getElementById("topic");
const numQuestionsSelect = document.getElementById("numQuestions");
const quizArea = document.getElementById("quizArea");
const scoreBoard = document.getElementById("scoreBoard");
const searchResults = document.getElementById("searchResults");
const searchQueryInput = document.getElementById("searchQueryInput");
const historyList = document.getElementById("historyList");
const runSearchBtn = document.getElementById("runSearchBtn");
const refreshStatsBtn = document.getElementById("refreshStatsBtn");

const questionsAskedNode = document.getElementById("questionsAsked");
const quizzesAttemptedNode = document.getElementById("quizzesAttempted");
const avgScoreNode = document.getElementById("avgScore");
const datasetCoverageNode = document.getElementById("datasetCoverage");

let currentQuiz = [];
let score = 0;
let answered = 0;

async function loadTopics() {
  try {
    const response = await fetch(`${API_BASE}/topics`);
    const topics = await response.json();
    for (const topic of topics) {
      const option = document.createElement("option");
      option.value = topic;
      option.textContent = topic;
      topicSelect.appendChild(option);
    }
  } catch (error) {
    // Keep topic dropdown default if backend is not yet available.
  }
}

function renderQuiz(questions) {
  quizArea.innerHTML = "";
  scoreBoard.textContent = "";
  score = 0;
  answered = 0;
  currentQuiz = questions;

  questions.forEach((q, index) => {
    const card = document.createElement("div");
    card.className = "question-card";

    const title = document.createElement("h4");
    title.textContent = `${index + 1}. ${q.question}`;
    card.appendChild(title);

    q.options.forEach((opt) => {
      const btn = document.createElement("button");
      btn.className = "option";
      btn.textContent = opt;
      btn.addEventListener("click", () => handleAnswer(btn, q.correct_answer, opt));
      card.appendChild(btn);
    });

    quizArea.appendChild(card);
  });
}

function handleAnswer(button, correctAnswer, selectedAnswer) {
  const parent = button.parentElement;
  const options = parent.querySelectorAll(".option");

  // Prevent re-answering this question.
  const isAlreadyAnswered = Array.from(options).some(
    (btn) => btn.classList.contains("correct") || btn.classList.contains("wrong")
  );
  if (isAlreadyAnswered) return;

  options.forEach((btn) => {
    if (btn.textContent === correctAnswer) {
      btn.classList.add("correct");
    }
  });

  if (selectedAnswer === correctAnswer) {
    score += 1;
    button.classList.add("correct");
  } else {
    button.classList.add("wrong");
  }

  answered += 1;
  scoreBoard.textContent = `Score: ${score}/${currentQuiz.length}`;

  if (answered === currentQuiz.length) {
    const percentage = Math.round((score / currentQuiz.length) * 100);
    scoreBoard.textContent += ` (${percentage}%)`;
    saveQuizResult(score, currentQuiz.length);
  }
}

async function generateQuiz() {
  try {
    const response = await fetch(`${API_BASE}/quiz`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        difficulty: difficultySelect.value,
        topic: topicSelect.value || null,
        num_questions: Number(numQuestionsSelect.value)
      })
    });

    const data = await response.json();
    renderQuiz(data.questions || []);
  } catch (error) {
    quizArea.innerHTML = "<p>Could not generate quiz. Check if backend is running.</p>";
  }
}

async function saveQuizResult(correctScore, totalQuestions) {
  try {
    await fetch(`${API_BASE}/quiz/result`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        difficulty: difficultySelect.value,
        topic: topicSelect.value || null,
        score: correctScore,
        total: totalQuestions
      })
    });
    loadAnalytics();
  } catch (error) {
    // Keep UX smooth if history save fails.
  }
}

async function runSmartSearch() {
  searchResults.innerHTML = "";
  const query = searchQueryInput.value.trim();
  if (!query) {
    searchResults.innerHTML = "<p>Please enter a query first.</p>";
    return;
  }
  try {
    const response = await fetch(`${API_BASE}/search`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query,
        mode: "normal"
      })
    });
    const data = await response.json();
    const matches = data.top_matches || [];
    if (!matches.length) {
      searchResults.innerHTML = "<p>No close match found.</p>";
      return;
    }

    matches.forEach((item, idx) => {
      const div = document.createElement("div");
      div.className = "result-item";
      div.innerHTML = `
        <strong>${idx + 1}. ${item.question}</strong>
        <div class="meta">Topic: ${item.topic} | Confidence: ${Math.round(item.confidence * 100)}%</div>
      `;
      searchResults.appendChild(div);
    });
  } catch (error) {
    searchResults.innerHTML = "<p>Smart search unavailable. Check backend.</p>";
  }
}

async function loadAnalytics() {
  try {
    const response = await fetch(`${API_BASE}/analytics`);
    const data = await response.json();
    questionsAskedNode.textContent = data.chat_questions_asked ?? 0;
    quizzesAttemptedNode.textContent = data.quizzes_attempted ?? 0;
    avgScoreNode.textContent = `${Math.round(data.average_quiz_percentage || 0)}%`;
    datasetCoverageNode.textContent = `${data.dataset_stats?.topics_count || 0} topics`;
    renderHistory(data.recent_quizzes || []);
  } catch (error) {
    // Ignore noisy analytics errors during initial load.
  }
}

function renderHistory(items) {
  historyList.innerHTML = "";
  if (!items.length) {
    historyList.innerHTML = "<p>No quiz attempts yet.</p>";
    return;
  }
  items.forEach((item) => {
    const card = document.createElement("div");
    card.className = "history-item";
    card.innerHTML = `
      <strong>${item.difficulty.toUpperCase()} - ${item.topic || "All Topics"}</strong>
      <div class="meta">Score: ${item.score}/${item.total} (${Math.round(item.percentage)}%)</div>
      <div class="meta">${new Date(item.created_at).toLocaleString()}</div>
    `;
    historyList.appendChild(card);
  });
}

generateQuizBtn.addEventListener("click", generateQuiz);
runSearchBtn.addEventListener("click", runSmartSearch);
refreshStatsBtn.addEventListener("click", loadAnalytics);
searchQueryInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter") runSmartSearch();
});

loadTopics();
loadAnalytics();
