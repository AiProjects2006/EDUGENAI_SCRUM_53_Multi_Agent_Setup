from typing import List, Dict, Optional, Union, Literal, Annotated, Any
from pydantic import BaseModel, Field


# ---------------- MCQ ----------------

class MCQQuestion(BaseModel):
    type: Literal["MCQ", "mcq", "Quiz", "QUIZ", "TimedQuiz", "TIMED_QUIZ"] = "MCQ"
    question: str
    options: List[str] = []
    answer: Optional[str] = None


# ---------------- True / False ----------------

class TrueFalseQuestion(BaseModel):
    type: Literal["TRUE_FALSE", "TrueFalse", "true_false", "TF"] = "TRUE_FALSE"
    question: str
    options: List[str] = ["True", "False"]
    answer: str


# ---------------- Fill Blank ----------------

class FillBlankQuestion(BaseModel):
    type: Literal["FillBlank", "FillInTheBlanks", "FILL_BLANK", "FILL_BLANKS"] = "FillBlank"
    question: str
    answer: str


# ---------------- Matching ----------------

class MatchItem(BaseModel):
    id: str
    text: str


class MatchingQuestion(BaseModel):
    type: Literal["Matching", "MATCHING", "matching", "MatchTheFollowing"] = "Matching"
    question: str
    leftItems: Optional[List[MatchItem]] = None
    rightItems: Optional[List[MatchItem]] = None
    answers: Optional[dict[str, str]] = None
    options: Optional[List[str]] = None
    answer: Optional[str] = None


# ---------------- Sorting ----------------

class SortingQuestion(BaseModel):
    type: Literal["Sorting", "SORTING", "sorting"] = "Sorting"
    question: str
    sortMode: Optional[str] = "sequence"
    items: Optional[List[str]] = None
    correctOrder: Optional[List[str]] = None
    correctGroups: Optional[Dict[str, List[str]]] = None
    options: Optional[List[str]] = None
    answer: Optional[str] = None


# ---------------- Drag Drop ----------------

class DragDropItem(BaseModel):
    id: str
    text: str


class DragDropTarget(BaseModel):
    id: str
    text: str


class DragDropQuestion(BaseModel):
    type: Literal["DragDrop", "DRAG_DROP", "drag_drop", "DragAndDrop"] = "DragDrop"
    question: str
    items: Optional[List[Any]] = None
    targets: Optional[List[Any]] = None
    answers: Optional[dict[str, str]] = None
    itemsToOrder: Optional[List[str]] = None
    options: Optional[List[str]] = None
    answer: Optional[str] = None


# ---------------- Poll ----------------

class PollQuestion(BaseModel):
    type: Literal["Poll", "POLL", "poll"] = "Poll"
    question: str
    options: List[str] = []
    correctAnswer: Optional[str] = None
    answer: Optional[str] = None
    graded: bool = False


# ---------------- Short Answer ----------------

class ShortAnswerQuestion(BaseModel):
    type: Literal["ShortAnswer", "SHORT_ANSWER", "short_answer", "ChallengeQuiz", "CHALLENGE_QUIZ"] = "ShortAnswer"
    question: str
    expectedAnswer: Optional[str] = None
    answer: Optional[str] = None
    keywords: Optional[List[str]] = None


# ---------------- Structured Essay ----------------

class StructuredEssayQuestion(BaseModel):
    type: Literal["StructuredEssay", "ESSAY", "STRUCTURED_ESSAY", "essay"] = "StructuredEssay"
    question: str
    expectedAnswer: Optional[str] = None
    answer: Optional[str] = None
    passage: Optional[str] = None
    keywords: Optional[List[str]] = None


# ---------------- Hotspot ----------------

class HotspotQuestion(BaseModel):
    type: Literal["Hotspot", "HOTSPOT", "hotspot"] = "Hotspot"
    question: str
    imageDescription: Optional[str] = None
    correctRegion: Optional[str] = None
    feedback: Optional[str] = None
    imageUrl: Optional[str] = None
    options: Optional[List[str]] = None
    answer: Optional[str] = None


# ---------------- Problem Solving ----------------

class ProblemSolvingQuestion(BaseModel):
    type: Literal["ProblemSolving", "PROBLEM_SOLVING", "problem_solving"] = "ProblemSolving"
    question: str
    expectedAnswer: Optional[str] = None
    answer: Optional[str] = None
    solutionSteps: Optional[List[str]] = None
    keywords: Optional[List[str]] = None


# ---------------- Application Based ----------------

class ApplicationBasedQuestion(BaseModel):
    type: Literal["ApplicationBased", "APPLICATION_BASED", "application_based", "APPLICATION"] = "ApplicationBased"
    scenario: Optional[str] = None
    question: str
    expectedAnswer: Optional[str] = None
    answer: Optional[str] = None
    options: Optional[List[str]] = None
    keywords: Optional[List[str]] = None


# -------- All supported activities --------

class ActivityResponse(BaseModel):
    status: str
    activityType: str
    questions: List[Any]


class EvaluationResponse(BaseModel):
    score: int
    feedback: str
    correct_answer: str