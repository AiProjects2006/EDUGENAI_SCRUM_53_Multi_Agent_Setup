from openai import OpenAI
from dotenv import load_dotenv
import json
import logging
import os
import re

load_dotenv()

log = logging.getLogger(__name__)


def ask_llm(prompt):
    openai_key = os.getenv("OPENAI_API_KEY")
    last_error = None

    if openai_key:
        for model_name in ("gpt-4.1-mini", "gpt-4o-mini"):
            try:
                client = OpenAI(api_key=openai_key)
                response = client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    temperature=0.7
                )
                content = response.choices[0].message.content
                if content:
                    return content
            except Exception as e:
                last_error = e
                log.warning(f"OpenAI call ({model_name}) failed: {e}")

    # Fallback to Gemini if OpenAI is unavailable or fails
    try:
        from content_analysis_agent.gemini_client import ask_llm as ask_gemini
        return ask_gemini(prompt)
    except Exception as gem_err:
        log.error(f"Gemini fallback in openai_client also failed: {gem_err}")
        raise RuntimeError(f"LLM generation failed: {last_error or gem_err}") from (last_error or gem_err)


def parse_json_response(response_text):
    """Safely extract and parse a JSON list of question objects from an LLM response."""
    if isinstance(response_text, list):
        return response_text
    if isinstance(response_text, dict):
        if "questions" in response_text and isinstance(response_text["questions"], list):
            return response_text["questions"]
        return [response_text]

    if not response_text or not str(response_text).strip():
        raise ValueError("Empty response received from LLM")

    cleaned = str(response_text).strip()
    # Strip markdown code fences if present
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    cleaned = cleaned.strip()

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        # Locate outermost JSON array [...] or object {...}
        arr_start = cleaned.find("[")
        arr_end = cleaned.rfind("]")
        if arr_start != -1 and arr_end != -1 and arr_end > arr_start:
            parsed = json.loads(cleaned[arr_start:arr_end + 1])
        else:
            obj_start = cleaned.find("{")
            obj_end = cleaned.rfind("}")
            if obj_start != -1 and obj_end != -1 and obj_end > obj_start:
                parsed = json.loads(cleaned[obj_start:obj_end + 1])
            else:
                raise

    if isinstance(parsed, dict):
        if "questions" in parsed and isinstance(parsed["questions"], list):
            return parsed["questions"]
        return [parsed]
    return parsed
