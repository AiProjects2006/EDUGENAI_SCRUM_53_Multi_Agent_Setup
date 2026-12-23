from question_generation_agent.strategies.question_strategy import QuestionStrategy
from question_generation_agent.openai_client import ask_llm, parse_json_response


class TrueFalseStrategy(QuestionStrategy):

    def generate(self, analysis, number_of_questions=5, *args, **kwargs):
        activity_type = kwargs.get('activity_type', 'True/False')
        grade_level = kwargs.get('grade_level', 'Grade 3')
        difficulty_level = kwargs.get('difficulty_level', 'EASY')
        subject = kwargs.get('subject', '')
        topic = kwargs.get('topic', '')
        if args and isinstance(args[0], str):
            activity_type = args[0]

        prompt = f"""
You are an expert instructional designer creating True/False questions for school students.

TARGET AUDIENCE: {grade_level} students
DIFFICULTY LEVEL: {difficulty_level}
SUBJECT: {subject}
TOPIC: {topic}

Generate exactly {number_of_questions} {activity_type} question(s) based on the analyzed content below.

ANALYZED CONTENT:
{analysis}

Rules:
- Adapt sentence structure and vocabulary to be appropriate for {grade_level} students at {difficulty_level} difficulty.
- Each question must be a single, clear, unambiguous factual statement (no compound or double-barreled statements).
- Each answer must be exactly "True" or "False".
- Include exactly two options: "True" and "False", in that order.
- Questions must be based only on the analyzed content, not outside knowledge.
- Aim for a roughly balanced mix of True and False statements across the set.
- False statements must contain a plausible but clearly incorrect modification of a fact from the content (not an unrelated or absurd claim).
- Do not repeat the same fact or topic across multiple questions.
- Do not include markdown, explanations, or text outside the JSON array.
- Return ONLY valid JSON, parseable by a standard JSON parser.

Format:

[
{{
    "question": "Plants use sunlight to produce food during photosynthesis.",
    "options": [
        "True",
        "False"
    ],
    "answer": "True"
}}
]
"""

        response = ask_llm(prompt)
        return parse_json_response(response)
