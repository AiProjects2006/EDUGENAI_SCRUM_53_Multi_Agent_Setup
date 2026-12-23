from google import genai
from dotenv import load_dotenv
import os
import logging
import time

# Load environment variables
load_dotenv()

log = logging.getLogger(__name__)

# Primary and fallback Gemini models
GEMINI_MODELS = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]


def _get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None
    return genai.Client(api_key=api_key)


def _ask_openai_fallback(prompt):
    openai_key = os.getenv("OPENAI_API_KEY")
    if not openai_key:
        return None
    from openai import OpenAI
    oa_client = OpenAI(api_key=openai_key)
    resp = oa_client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.5
    )
    return resp.choices[0].message.content


def ask_llm(prompt):
    last_error = None
    gemini_client = _get_gemini_client()
    if gemini_client is not None:
        for model_name in GEMINI_MODELS:
            for attempt in range(2):
                try:
                    response = gemini_client.models.generate_content(
                        model=model_name,
                        contents=prompt
                    )
                    if response and response.text:
                        return response.text
                except Exception as e:
                    last_error = e
                    log.warning(f"Gemini call ({model_name}, attempt {attempt+1}) error: {e}")
                    time.sleep(1.0)

    # Fallback to OpenAI if Gemini key is missing or quota-limited
    try:
        fallback_text = _ask_openai_fallback(prompt)
        if fallback_text:
            return fallback_text
    except Exception as oa_err:
        log.warning(f"OpenAI fallback in gemini_client failed: {oa_err}")
        last_error = last_error or oa_err

    raise RuntimeError(f"All LLM providers failed: {last_error}") from last_error
