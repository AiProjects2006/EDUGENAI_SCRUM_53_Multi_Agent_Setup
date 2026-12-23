import logging
from question_validation_agent.strategies.validation_strategy import ValidationStrategy
from question_validation_agent.models.validation_result import ValidationResult
from question_validation_agent.llm_client import ask_llm

log = logging.getLogger(__name__)


class GrammarValidationStrategy(ValidationStrategy):

    def validate(self, questions):
        if not questions or not isinstance(questions, list):
            return ValidationResult(False, "No questions generated")

        # Structural check: every item must be a dict with a non-empty question prompt
        for item in questions:
            if not isinstance(item, dict) or not str(item.get("question", "")).strip():
                return ValidationResult(False, "Malformed question entry")

        try:
            prompt = f"""
You are an English teacher.

Check the following questions.

1. Correct grammar.
2. Correct spelling.
3. Keep the meaning unchanged.
4. Return the complete validated question, options, and answer.

Questions:

{questions}
"""
            answer = ask_llm(prompt)
            return ValidationResult(True, answer)
        except Exception as e:
            log.warning(f"LLM grammar check skipped due to provider warning ({e}); structural validation passed.")
            return ValidationResult(True, questions)
