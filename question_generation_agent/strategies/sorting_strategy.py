from question_generation_agent.strategies.question_strategy import QuestionStrategy
from question_generation_agent.openai_client import ask_llm, parse_json_response


class SortingStrategy(QuestionStrategy):

    def generate(self, analysis, number_of_questions=5, *args, **kwargs):
        grade_level = kwargs.get("grade_level", "Grade 3")
        difficulty_level = kwargs.get("difficulty_level", "EASY")
        subject = kwargs.get("subject", "")
        topic = kwargs.get("topic", "")

        prompt = f"""
You are an expert instructional designer creating Category Sorting educational activities for school students.

TARGET AUDIENCE: {grade_level} students
DIFFICULTY LEVEL: {difficulty_level}
SUBJECT: {subject}
TOPIC: {topic}

Generate exactly {number_of_questions} category-sorting question(s) from the following content:

{analysis}

Rules:
- Adapt concepts and vocabulary for {grade_level} students at {difficulty_level} difficulty.
- Each sorting question must define 2 or 3 clear, meaningful categories in "correctGroups", with a total of 4 to 6 items across those categories.
- List all items (in mixed order) inside "items".
- Set "sortMode" to "category".
- Do not reuse identical categories and items across questions.
- Return ONLY valid JSON without markdown or explanations.

Format:
[
  {{
    "question": "Sort the following items into the correct categories.",
    "sortMode": "category",
    "categories": [
      "Raw Materials",
      "Products"
    ],
    "items": [
      "Carbon Dioxide",
      "Oxygen",
      "Glucose",
      "Water"
    ],
    "correctOrder": null,
    "correctGroups": {{
      "Raw Materials": [
        "Carbon Dioxide",
        "Water"
      ],
      "Products": [
        "Glucose",
        "Oxygen"
      ]
    }}
  }}
]
"""

        response = ask_llm(prompt)
        data = parse_json_response(response)
        for q in data:
            if isinstance(q, dict):
                groups = q.get("correctGroups")
                if isinstance(groups, dict) and groups:
                    q["sortMode"] = "category"
                    if not q.get("categories"):
                        q["categories"] = list(groups.keys())
                    if not q.get("items"):
                        all_items = []
                        for grp_items in groups.values():
                            if isinstance(grp_items, list):
                                all_items.extend(grp_items)
                        q["items"] = all_items
                elif q.get("correctOrder"):
                    q["sortMode"] = "sequence"
        return data
