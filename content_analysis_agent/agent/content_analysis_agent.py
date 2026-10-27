class ContentAnalysisAgent:

    def __init__(self, strategy):
        self.strategy = strategy

    def set_strategy(self, strategy):
        self.strategy = strategy

    def analyze(self, content, topic=None, **kwargs):
        return self.strategy.analyze(content, topic=topic, **kwargs)