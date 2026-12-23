from question_generation_agent.strategies.question_strategy import QuestionStrategy
from question_generation_agent.openai_client import ask_llm, parse_json_response


class PollStrategy(QuestionStrategy):

    def generate(self, analysis, number_of_questions=5, *args, **kwargs):
        grade_level = kwargs.get("grade_level", "Grade 3")
        difficulty_level = kwargs.get("difficulty_level", "EASY")
        subject = kwargs.get("subject", "")
        topic = kwargs.get("topic", "")

        prompt = f"""
You are an expert instructional designer creating engaging classroom Poll questions for school students.

TARGET AUDIENCE: {grade_level} students
DIFFICULTY LEVEL: {difficulty_level}
SUBJECT: {subject}
TOPIC: {topic}

Generate exactly {number_of_questions} poll question(s) using this lesson content:

{analysis}

Rules:
- Adapt vocabulary and style for {grade_level} students at {difficulty_level} difficulty.
- Each poll must have 4 options and one best/correct answer ("correctAnswer" and "answer") that matches one of the 4 options.
- Set "graded" to true.
- Return ONLY valid JSON without markdown or explanations.

Format:
[
  {{
    "question": "Which gas is released during photosynthesis?",
    "options": [
      "Carbon dioxide",
      "Oxygen",
      "Nitrogen",
      "Hydrogen"
    ],
    "correctAnswer": "Oxygen",
    "answer": "Oxygen",
    "graded": true
  }}
]
"""

        response = ask_llm(prompt)
        data = parse_json_response(response)
        for q in data:
            if isinstance(q, dict):
                ans = q.get("correctAnswer") or q.get("answer")
                if ans:
                    q["correctAnswer"] = ans
                    q["answer"] = ans
        return data
