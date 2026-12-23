from question_generation_agent.strategies.question_strategy import QuestionStrategy
from question_generation_agent.openai_client import ask_llm, parse_json_response


class MCQStrategy(QuestionStrategy):

    def generate(self, analysis, number_of_questions=5, *args, **kwargs):
        grade_level = kwargs.get("grade_level", "Grade 3")
        difficulty_level = kwargs.get("difficulty_level", "EASY")
        subject = kwargs.get("subject", "")
        topic = kwargs.get("topic", "")

        prompt = f"""
You are an expert instructional designer creating multiple-choice questions (MCQs) for school students.

TARGET AUDIENCE: {grade_level} students
DIFFICULTY LEVEL: {difficulty_level}
SUBJECT: {subject}
TOPIC: {topic}

Generate exactly {number_of_questions} MCQ question(s) based on the analyzed content below.

ANALYZED CONTENT:
{analysis}

Rules:
- Adapt the vocabulary, sentence structure, and conceptual complexity specifically for {grade_level} students.
- For EASY difficulty: Use clear, simple, straightforward recall questions and easily distinguishable distractors.
- For MEDIUM difficulty: Test basic understanding, classification, and practical examples.
- For HARD difficulty: Test deeper comprehension, reasoning, and application.
- Provide exactly 4 options per question.
- Exactly one option must be correct; the other 3 must be plausible but clearly incorrect distractors.
- Distractors must be educational and relevant to the topic (no silly or nonsense options).
- Do not reuse the same question or answer across items.
- "answer" must exactly match one of the strings in "options".
- Do not include markdown or text outside the JSON array.
- Return ONLY valid JSON, parseable by a standard JSON parser.

Format:

[
    {{
        "question": "What is...",
        "options": [
            "Option A",
            "Option B",
            "Option C",
            "Option D"
        ],
        "answer": "Option A"
    }}
]
"""
        response = ask_llm(prompt)
        return parse_json_response(response)
