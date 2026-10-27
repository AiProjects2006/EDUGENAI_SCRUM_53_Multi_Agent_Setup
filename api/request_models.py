from typing import Optional
from pydantic import BaseModel


class ActivityRequest(BaseModel):
    subject: str = "Science"    # Default if you don't send "subject"
    topic: str = "General Science"
    activityType: str = "MCQ"
    numberOfQuestions: int = 5
    difficultyLevel: Optional[str] = "MEDIUM"
    gradeLevel: Optional[str] = "GRADE_3"
    lessonContent: Optional[str] = None


class EvaluationRequest(BaseModel):
    student_answer: str
    correct_answer: str

