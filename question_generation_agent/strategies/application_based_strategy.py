from question_generation_agent.strategies.question_strategy import QuestionStrategy
from question_generation_agent.openai_client import ask_llm, parse_json_response


class ApplicationBasedStrategy(QuestionStrategy):

    def generate(self, analysis, number_of_questions=5, *args, **kwargs):
        grade_level = kwargs.get("grade_level", "Grade 3")
        difficulty_level = kwargs.get("difficulty_level", "EASY")
        subject = kwargs.get("subject", "")
        topic = kwargs.get("topic", "")

        prompt = f"""
You are an expert instructional designer creating real-world Application-Based questions for school students.

TARGET AUDIENCE: {grade_level} students
DIFFICULTY LEVEL: {difficulty_level}
SUBJECT: {subject}
TOPIC: {topic}

Generate exactly {number_of_questions} application-based question(s) using the lesson content below.

CONTENT:
{analysis}

Rules:
- Adapt scenario realism and vocabulary for {grade_level} students at {difficulty_level} difficulty.
- Each item MUST include:
  1. "scenario": A realistic everyday situation (1-3 sentences) where the student applies knowledge from the lesson.
  2. "question": A clear question asking the student to solve, decide, or predict based on the scenario.
  3. "options": Exactly 4 plausible action/conclusion choices.
  4. "answer": Must EXACTLY match the single correct string in "options".
  5. "expectedAnswer": A 1-2 sentence explanation of why that choice works best.
  6. "keywords": 2-4 key terms from the explanation.
- Do not ask simple definition recall questions; require applying concepts to the scenario.
- Return ONLY valid JSON without markdown.

Format:
[
  {{
    "scenario": "Maya places one potted plant beside a bright sunny window and an identical plant inside a dark closet for a week while watering both equally.",
    "question": "What will Maya observe at the end of the week and why?",
    "options": [
      "The window plant grows healthily because it receives sunlight for photosynthesis",
      "The closet plant grows faster because darkness saves water",
      "Both plants grow equally because they received the same amount of water",
      "Neither plant grows because indoor air has no carbon dioxide"
    ],
    "answer": "The window plant grows healthily because it receives sunlight for photosynthesis",
    "expectedAnswer": "The plant near the sunny window will stay green and produce more food because sunlight provides energy for photosynthesis.",
    "keywords": [
      "sunlight",
      "photosynthesis",
      "energy"
    ]
  }}
]
"""

        response = ask_llm(prompt)
        data = parse_json_response(response)
        for q in data:
            if isinstance(q, dict):
                if not q.get("answer") and isinstance(q.get("options"), list) and q["options"]:
                    q["answer"] = q["options"][0]
                if not q.get("expectedAnswer") and q.get("answer"):
                    q["expectedAnswer"] = q["answer"]
        return data
