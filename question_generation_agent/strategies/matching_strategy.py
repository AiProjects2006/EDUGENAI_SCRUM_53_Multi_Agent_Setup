from question_generation_agent.strategies.question_strategy import QuestionStrategy
from question_generation_agent.openai_client import ask_llm, parse_json_response


class MatchingStrategy(QuestionStrategy):

    def generate(self, analysis, number_of_questions=5, *args, **kwargs):
        grade_level = kwargs.get("grade_level", "Grade 3")
        difficulty_level = kwargs.get("difficulty_level", "EASY")
        subject = kwargs.get("subject", "")
        topic = kwargs.get("topic", "")

        prompt = f"""
You are an expert instructional designer creating Match the Following activities for school students.

TARGET AUDIENCE: {grade_level} students
DIFFICULTY LEVEL: {difficulty_level}
SUBJECT: {subject}
TOPIC: {topic}

Generate exactly {number_of_questions} Match the Following question(s) using the educational content below.

Content:
{analysis}

Rules:
- Adapt vocabulary and concepts for {grade_level} students at {difficulty_level} difficulty.
- Each question must include 3 or 4 "leftItems" (terms, concepts, or examples) and the corresponding 3 or 4 "rightItems" (definitions, functions, or matching facts).
- Each item in "leftItems" must have a unique string "id" ("1", "2", "3", ...) and "text".
- Each item in "rightItems" must have a unique string "id" ("A", "B", "C", ...) and "text".
- "answers" maps each left item id to its correct right item id (e.g. {{"1": "A", "2": "B", "3": "C"}}).
- Do not repeat the exact same pairs across different questions.
- Return ONLY valid JSON. Do not return markdown or explanations.

Format:
[
  {{
    "question": "Match each concept on the left with its correct description on the right.",
    "leftItems": [
      {{"id": "1", "text": "Photosynthesis"}},
      {{"id": "2", "text": "Chlorophyll"}},
      {{"id": "3", "text": "Roots"}}
    ],
    "rightItems": [
      {{"id": "A", "text": "Process plants use to make food"}},
      {{"id": "B", "text": "Green pigment that captures sunlight"}},
      {{"id": "C", "text": "Absorb water and minerals from soil"}}
    ],
    "answers": {{
      "1": "A",
      "2": "B",
      "3": "C"
    }}
  }}
]
"""

        response = ask_llm(prompt)
        return parse_json_response(response)
