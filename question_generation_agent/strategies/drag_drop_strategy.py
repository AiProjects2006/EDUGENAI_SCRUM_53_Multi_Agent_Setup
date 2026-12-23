from question_generation_agent.strategies.question_strategy import QuestionStrategy
from question_generation_agent.openai_client import ask_llm, parse_json_response
import re


class DragDropStrategy(QuestionStrategy):

    def generate(self, analysis, number_of_questions=5, *args, **kwargs):
        grade_level = kwargs.get("grade_level", "Grade 3")
        difficulty_level = kwargs.get("difficulty_level", "EASY")
        subject = kwargs.get("subject", "")
        topic = kwargs.get("topic", "")

        prompt = f"""
You are an expert instructional designer creating sequential Drag-and-Drop ordering activities for school students.

TARGET AUDIENCE: {grade_level} students
DIFFICULTY LEVEL: {difficulty_level}
SUBJECT: {subject}
TOPIC: {topic}

Generate exactly {number_of_questions} sequential drag-and-drop ordering question(s) using the lesson content below:

{analysis}

Rules:
- Adapt vocabulary and sequence complexity for {grade_level} students at {difficulty_level} difficulty.
- Each question must provide 4 items in "itemsToOrder" listed in their EXACT CORRECT chronological, logical, or magnitude order (the UI will shuffle them for the student).
- IMPORTANT: Do NOT prefix items with "Step 1:", "1.", "First,", etc., because that would reveal the answer when shuffled. Write clean, standalone descriptions for each stage or item.
- Return ONLY valid JSON without markdown or explanations.

Format:
[
  {{
    "question": "Arrange the following stages in the correct order from start to finish:",
    "itemsToOrder": [
      "Roots absorb water from the soil",
      "Water travels upward through the stem",
      "Leaves capture sunlight using chlorophyll",
      "Glucose and oxygen are produced"
    ]
  }}
]
"""

        response = ask_llm(prompt)
        data = parse_json_response(response)
        for q in data:
            if isinstance(q, dict) and isinstance(q.get("itemsToOrder"), list):
                q["itemsToOrder"] = [
                    re.sub(r"^(?:step\s*\d+\s*[:.\-]\s*|\d+\s*[.)\-:]\s*)", "", str(item), flags=re.IGNORECASE).strip()
                    for item in q["itemsToOrder"]
                ]
        return data
