from question_generation_agent.openai_client import ask_llm as _shared_ask_llm


def ask_llm(prompt):
    return _shared_ask_llm(prompt)
