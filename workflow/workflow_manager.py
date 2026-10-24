from content_analysis_agent.agent.content_analysis_agent import ContentAnalysisAgent
from question_generation_agent.agent.question_generation_agent import QuestionGenerationAgent
from question_validation_agent.agent.question_validation_agent import QuestionValidationAgent
from answer_evaluation_agent.agent.answer_evaluation_agent import AnswerEvaluationAgent

from content_analysis_agent.strategies.pdf_strategy import PDFAnalysisStrategy
from question_generation_agent.strategies.mcq_strategy import MCQStrategy
from question_generation_agent.strategies.fill_blank_strategy import FillBlankStrategy
from question_generation_agent.strategies.true_false_strategy import TrueFalseStrategy
from question_generation_agent.strategies.matching_strategy import MatchingStrategy
from question_generation_agent.strategies.sorting_strategy import SortingStrategy
from question_generation_agent.strategies.drag_drop_strategy import DragDropStrategy
from question_generation_agent.strategies.poll_strategy import PollStrategy
from question_generation_agent.strategies.short_answer_strategy import ShortAnswerStrategy
from question_generation_agent.strategies.hotspot_strategy import HotspotStrategy
from question_generation_agent.strategies.problem_solving_strategy import ProblemSolvingStrategy
from question_generation_agent.strategies.application_based_strategy import ApplicationBasedStrategy
from question_validation_agent.strategies.grammar_validation_strategy import GrammarValidationStrategy
from answer_evaluation_agent.strategies.mcq_strategy import MCQStrategy as EvaluationStrategy



class WorkflowManager:

    def __init__(self):
        # Create fresh agents for each instance
        self.content_agent = ContentAnalysisAgent(
            PDFAnalysisStrategy()
        )

        self.question_agent = QuestionGenerationAgent(
            MCQStrategy()
        )

        self.validation_agent = QuestionValidationAgent(
            GrammarValidationStrategy()
        )

        self.answer_agent = AnswerEvaluationAgent(
            EvaluationStrategy()
        )

    def run(self, lesson, activity_type, number_of_questions):
        # Create fresh content analysis strategy for each request
        # This ensures RAG clears cache between different subjects
        self.content_agent.strategy = PDFAnalysisStrategy()

        # Content Analysis Agent
        #print("========== Content Analysis Agent ==========")

        analysis = self.content_agent.analyze(lesson)

        #print(analysis)
        #print("--------------------------------")

        # Question Generation Agent
        #print("========== Question Generation Agent ==========")

        # Select Strategy (supporting standard enums and formatted strings)
        norm_type = "".join(c for c in str(activity_type).upper() if c.isalnum())
        if norm_type in ["MCQ", "QUIZ", "TIMEDQUIZ"]:
            self.question_agent.strategy = MCQStrategy()

        elif norm_type in ["FILLINTHEBLANKS", "FILLBLANK", "FILLBLANKS"]:
            self.question_agent.strategy = FillBlankStrategy()

        elif norm_type in ["MATCHING", "MATCHTHEFOLLOWING"]:
            self.question_agent.set_strategy(MatchingStrategy())

        elif norm_type in ["SORTING"]:
            self.question_agent.set_strategy(SortingStrategy())

        elif norm_type in ["DRAGDROP", "DRAGANDDROP"]:
            self.question_agent.set_strategy(DragDropStrategy())

        elif norm_type in ["POLL"]:
            self.question_agent.set_strategy(PollStrategy())

        elif norm_type in ["TRUEFALSE", "TF"]:
            self.question_agent.strategy = TrueFalseStrategy()

        elif norm_type in ["SHORTANSWER", "STRUCTUREDESSAY", "ESSAY", "CHALLENGEQUIZ"]:
            self.question_agent.set_strategy(ShortAnswerStrategy())

        elif norm_type in ["HOTSPOT", "HOTSPOTACTIVITY"]:
            self.question_agent.set_strategy(HotspotStrategy())

        elif norm_type in ["PROBLEMSOLVING", "PROBLEMSOLVINGEXERCISE"]:
            self.question_agent.set_strategy(ProblemSolvingStrategy())

        elif norm_type in ["APPLICATIONBASED", "APPLICATION", "APPLICATIONBASEDQUESTIONS"]:
            self.question_agent.set_strategy(ApplicationBasedStrategy())

        else:
            # Fallback to MCQ rather than failing
            self.question_agent.strategy = MCQStrategy()

        questions = self.question_agent.generate(
            analysis,
            number_of_questions
        )

        #print(questions)
        #print("--------------------------------")

        # Question Validation Agent
        #print("========== Question Validation Agent ==========")

        validated_questions = self.validation_agent.validate(
            questions
        )

        #print(validated_questions)
        #print("--------------------------------")

        return validated_questions

    def evaluate(self, student_answer, correct_answer):

        #print("========== Answer Evaluation Agent ==========")

        result = self.answer_agent.evaluate(
            student_answer,
            correct_answer
        )

        #print("Student Answer :", student_answer)
        #print("Correct Answer :", correct_answer)
        #print("Score :", result.score)
        #print("Feedback :", result.feedback)

        return result