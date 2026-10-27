from question_generation_agent.strategies.question_strategy import QuestionStrategy
from question_generation_agent.openai_client import ask_llm
import json

class HotspotStrategy(QuestionStrategy):

    def generate(self, analysis, number_of_questions=5, *args, **kwargs):

        prompt = f"""
Generate {number_of_questions} hotspot educational activities
from the following educational content.

CONTENT:
{analysis}

A hotspot activity contains:
- a question
- an image description
- the part of the image that should be selected

Return ONLY valid JSON.

Format:

[
  {{
    "question": "Click on the part of the plant where most photosynthesis occurs.",
    "imageDescription": "A labelled diagram of a flowering plant showing roots, stem, leaves and flower.",
    "imageUrl": "https://images.unsplash.com/photo-1530595467537-0b5996c41f2d?auto=format&fit=crop&w=600&q=80",
    "correctRegion": "leaf",
    "feedback": "Photosynthesis mainly occurs in the leaves because they contain chlorophyll."
  }}
]

Rules:
- The hotspot must be visually identifiable.
- Include the imageUrl field with an educational diagram image URL.
- Do not invent pixel coordinates.
- Do not include markdown.
"""

        response = ask_llm(prompt)
        data = json.loads(response)
        default_img = "https://images.unsplash.com/photo-1530595467537-0b5996c41f2d?auto=format&fit=crop&w=600&q=80"
        if isinstance(data, list):
            for q in data:
                if isinstance(q, dict) and not q.get("imageUrl"):
                    q["imageUrl"] = default_img
        return data