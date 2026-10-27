from abc import ABC, abstractmethod

class QuestionStrategy(ABC):

    @abstractmethod
    def generate(self, content, number_of_questions=5, *args, **kwargs):
        pass