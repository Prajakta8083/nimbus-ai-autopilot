import os
import re
from typing import List
import time
from urllib import response
from dotenv import load_dotenv
from google import genai

load_dotenv()  # reads the .env file and loads variables into the environment

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise RuntimeError(
        "GEMINI_API_KEY environment variable is not set. "
        "Get one at https://aistudio.google.com/apikey and set it in .env"
    )

client = genai.Client(api_key=GEMINI_API_KEY)
# Model names get retired by Google. Keep it configurable so a retirement is an env-var change, not a redeploy of code.
MODEL_NAME = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")


def _generate(prompt: str) -> str:
    max_attempts = 3

    for attempt in range(max_attempts):
        start = time.perf_counter()

        try:
            print(
                f"Gemini request started. "
                f"Attempt {attempt + 1}/{max_attempts}"
            )

            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
            )

            elapsed = time.perf_counter() - start

            print(f"Gemini response received in {elapsed:.2f} seconds")

            if response.text is None:
                raise ValueError("Gemini returned an empty response.")

            return response.text.strip()

        except Exception as e:
            elapsed = time.perf_counter() - start
            error_code = getattr(e, "code", None)

            print(
                f"Gemini request failed after {elapsed:.2f}s. "
                f"Error: {type(e).__name__}, "
                f"Code: {error_code}"
            )

            retryable_codes = (429, 500, 502, 503, 504)

            if error_code not in retryable_codes:
                raise

            if attempt == max_attempts - 1:
                raise

            wait_time = 2 ** (attempt + 1)
            print(f"Retrying in {wait_time} seconds...")
            time.sleep(wait_time)

def summarize_text(text: str) -> str:
    prompt = f"Summarize the following text in 2-3 concise sentences:\n\n{text}"
    return _generate(prompt)


def extract_tasks(text: str) -> List[str]:
    prompt = (
        "Extract a list of clear, actionable tasks from the text below. "
        "Return ONLY the tasks, one per line, no numbering, no extra commentary.\n\n"
        f"{text}"
    )
    result = _generate(prompt)
    if not result.strip():
        return []

    
    tasks = []

    for line in result.splitlines():
        cleaned_line = re.sub(
            r"^\s*(?:\d+[.)]\s*|[-•]\s*)",
            "",
            line
        ).strip()

        if cleaned_line:
            tasks.append(cleaned_line)

    return tasks


def plan_day(tasks: List[str]) -> str:
    task_list = "\n".join(f"- {t}" for t in tasks)
    prompt = (
        "Given the following tasks, create a realistic daily schedule with time "
        "blocks. Prioritize based on likely urgency and effort. Keep it concise.\n\n"
        f"{task_list}"
    )
    return _generate(prompt)
