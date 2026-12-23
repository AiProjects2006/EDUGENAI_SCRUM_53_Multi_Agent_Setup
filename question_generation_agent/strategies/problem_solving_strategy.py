from question_generation_agent.strategies.question_strategy import QuestionStrategy
from question_generation_agent.openai_client import ask_llm, parse_json_response


class ProblemSolvingStrategy(QuestionStrategy):

    def generate(self, analysis, number_of_questions=5, *args, **kwargs):
        grade_level = kwargs.get("grade_level", "Grade 3")
        difficulty_level = kwargs.get("difficulty_level", "EASY")
        subject = kwargs.get("subject", "")
        topic = kwargs.get("topic", "")

        prompt = f"""
You are an expert instructional designer creating Problem-Solving exercises for school students.

TARGET AUDIENCE: {grade_level} students
DIFFICULTY LEVEL: {difficulty_level}
SUBJECT: {subject}
TOPIC: {topic}

Generate exactly {number_of_questions} problem-solving exercise(s) from the educational content below.

CONTENT:
{analysis}

Rules:
- Adapt problem complexity, numbers, and language for {grade_level} students at {difficulty_level} difficulty.
- Each problem must require the learner to apply concepts, calculations, logical reasoning, or multi-step thinking based on the lesson content.
- Provide a concise, clear "expectedAnswer", 2-4 logical "solutionSteps", and 2-5 essential "keywords" (or exact numerical value if it is a math problem) for grading.
- Return ONLY valid JSON without markdown.

Format:
[
  {{
    "question": "A plant receives 8 hours of sunlight per day. Explain how moving it to a shaded corner with 2 hours of sunlight affects photosynthesis.",
    "expectedAnswer": "Moving the plant to shade decreases the rate of photosynthesis because less light energy is available to make glucose.",
    "solutionSteps": [
      "Identify sunlight as the energy source needed for photosynthesis.",
      "Compare 8 hours vs 2 hours of light exposure.",
      "Conclude that less light energy slows down glucose production."
    ],
    "keywords": [
      "decreases",
      "light energy",
      "photosynthesis",
      "glucose"
    ]
  }}
]
"""

        response = ask_llm(prompt)
        data = parse_json_response(response)
        for q in data:
            if isinstance(q, dict) and q.get("expectedAnswer") and not q.get("answer"):
                q["answer"] = q["expectedAnswer"]
        return data
