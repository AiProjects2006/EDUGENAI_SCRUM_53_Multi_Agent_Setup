import re
from answer_evaluation_agent.strategies.evaluation_strategy import EvaluationStrategy
from answer_evaluation_agent.models.evaluation_result import EvaluationResult
from question_generation_agent.openai_client import ask_llm, parse_json_response

STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of",
    "with", "by", "from", "is", "are", "was", "were", "be", "been", "it", "this",
    "that", "as", "into", "their", "they", "them", "can", "will", "used", "uses"
}


class MCQStrategy(EvaluationStrategy):

    def evaluate(self, student_answer, correct_answer):
        s_clean = str(student_answer or "").strip()
        c_clean = str(correct_answer or "").strip()

        if not s_clean:
            return EvaluationResult(
                score=0,
                feedback=f"No answer provided. Expected answer: '{c_clean}'."
            )

        if s_clean.lower() == c_clean.lower():
            return EvaluationResult(
                score=1,
                feedback="Correct Answer!"
            )

        # For multi-word expected answers (short answer / problem solving / application based), check key concept coverage
        c_words = [
            w for w in re.findall(r"[a-z0-9]+", c_clean.lower())
            if len(w) > 2 and w not in STOPWORDS
        ]
        if len(c_words) >= 3:
            s_lower = s_clean.lower()
            matched = [w for w in set(c_words) if w in s_lower]
            ratio = len(matched) / max(1, len(set(c_words)))
            if ratio >= 0.5:
                return EvaluationResult(
                    score=1,
                    feedback=f"Good answer! You covered the key concepts ({', '.join(matched[:4])}). Model answer: {c_clean}"
                )
            # Optional LLM semantic evaluation for borderline open-ended responses
            try:
                prompt = f"""Evaluate whether the student's answer is conceptually correct compared to the expected answer.
Expected Answer: {c_clean}
Student Answer: {s_clean}

Return ONLY valid JSON: {{"score": 1, "feedback": "..."}} if mostly correct, or {{"score": 0, "feedback": "..."}} if incorrect."""
                parsed = parse_json_response(ask_llm(prompt))
                if parsed and isinstance(parsed[0], dict) and "score" in parsed[0]:
                    return EvaluationResult(
                        score=int(bool(parsed[0]["score"])),
                        feedback=str(parsed[0].get("feedback") or f"Expected answer: '{c_clean}'.")
                    )
            except Exception:
                pass

        return EvaluationResult(
            score=0,
            feedback=f"Not quite right. Expected answer: '{c_clean}'."
        )
