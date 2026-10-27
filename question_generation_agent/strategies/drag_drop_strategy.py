import json

from question_generation_agent.strategies.question_strategy import QuestionStrategy
from question_generation_agent.openai_client import ask_llm


class DragDropStrategy(QuestionStrategy):

    def generate(self, analysis, number_of_questions=5, *args, **kwargs):

        prompt = f"""
Generate {number_of_questions} sequential drag-and-drop educational ordering activities
using the following lesson content:

{analysis}

Return ONLY valid JSON.

Use exactly this structure:

[
  {{
    "question": "Arrange the following stages in the correct chronological order:",
    "itemsToOrder": [
      "Step 1: First essential process",
      "Step 2: Second intermediate stage",
      "Step 3: Third development step",
      "Step 4: Final output and result"
    ]
  }}
]

Do not include markdown.
Do not include ```json.
Do not include explanations.
"""

        response = ask_llm(prompt)

        return json.loads(response)