from google import genai
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Create Gemini client
client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

import logging
import time

log = logging.getLogger(__name__)

# Primary and fallback Gemini models
GEMINI_MODELS = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]

def ask_llm(prompt):
    last_error = None
    for model_name in GEMINI_MODELS:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt
                )
                if response and response.text:
                    return response.text
            except Exception as e:
                last_error = e
                log.warning(f"Gemini call ({model_name}, attempt {attempt+1}) error: {e}")
                time.sleep(1.5)
    raise RuntimeError(f"All Gemini models failed: {last_error}") from last_error