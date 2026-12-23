from question_generation_agent.strategies.question_strategy import QuestionStrategy
from question_generation_agent.openai_client import ask_llm, parse_json_response


SUBJECT_DIAGRAM_URLS = {
    "mathematics": "https://images.unsplash.com/photo-1635070041078-e363dbe005cb?auto=format&fit=crop&w=800&q=80",
    "math": "https://images.unsplash.com/photo-1635070041078-e363dbe005cb?auto=format&fit=crop&w=800&q=80",
    "ict": "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=800&q=80",
    "computer": "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=800&q=80",
    "science": "https://images.unsplash.com/photo-1530595467537-0b5996c41f2d?auto=format&fit=crop&w=800&q=80",
    "environmental": "https://images.unsplash.com/photo-1530595467537-0b5996c41f2d?auto=format&fit=crop&w=800&q=80",
}


class HotspotStrategy(QuestionStrategy):

    def generate(self, analysis, number_of_questions=5, *args, **kwargs):
        grade_level = kwargs.get("grade_level", "Grade 3")
        difficulty_level = kwargs.get("difficulty_level", "EASY")
        subject = kwargs.get("subject", "")
        topic = kwargs.get("topic", "")

        prompt = f"""
You are an expert instructional designer creating interactive Hotspot visual identification activities for school students.

TARGET AUDIENCE: {grade_level} students
DIFFICULTY LEVEL: {difficulty_level}
SUBJECT: {subject}
TOPIC: {topic}

Generate exactly {number_of_questions} hotspot activity question(s) from the educational content below.

CONTENT:
{analysis}

Rules:
- Adapt concepts and labels for {grade_level} students at {difficulty_level} difficulty.
- Each hotspot question describes an educational visual diagram in "imageDescription", asks the student to click on a specific target region in "question", specifies "correctRegion" (matching the correct region's label), provides 4 distinct hotspot zones in "regions" with percentage positions ("x": 15-85, "y": 15-85) spread cleanly across the visual canvas without overlapping, and marks exactly one region with "isCorrect": true.
- Include a helpful educational "feedback" explanation.
- Return ONLY valid JSON without markdown.

Format:
[
  {{
    "question": "Click on the hotspot marker representing the part of the plant where most photosynthesis occurs.",
    "imageDescription": "Diagram of a flowering plant showing Flower, Leaves, Stem, and Roots.",
    "correctRegion": "Leaves",
    "regions": [
      {{"id": "r1", "label": "Flower", "x": 50, "y": 18, "width": 22, "height": 16, "isCorrect": false}},
      {{"id": "r2", "label": "Leaves", "x": 30, "y": 45, "width": 24, "height": 18, "isCorrect": true}},
      {{"id": "r3", "label": "Stem", "x": 68, "y": 52, "width": 22, "height": 18, "isCorrect": false}},
      {{"id": "r4", "label": "Roots", "x": 50, "y": 80, "width": 26, "height": 16, "isCorrect": false}}
    ],
    "feedback": "Photosynthesis mainly occurs in the leaves because they contain chlorophyll to capture sunlight."
  }}
]
"""

        response = ask_llm(prompt)
        data = parse_json_response(response)

        subj_lower = str(subject).lower()
        default_img = "https://images.unsplash.com/photo-1530595467537-0b5996c41f2d?auto=format&fit=crop&w=800&q=80"
        for key, url in SUBJECT_DIAGRAM_URLS.items():
            if key in subj_lower:
                default_img = url
                break

        if isinstance(data, list):
            for q in data:
                if isinstance(q, dict):
                    if not q.get("imageUrl") or not str(q.get("imageUrl")).startswith("http"):
                        q["imageUrl"] = default_img
                    if not q.get("answer") and q.get("correctRegion"):
                        q["answer"] = q["correctRegion"]
        return data
