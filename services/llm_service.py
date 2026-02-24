import os
import json
import logging
import requests


class LLMService:

    def __init__(self, model="gemma:2b"):
        self.model = model
        self.url = os.getenv(
            "JBMS_LLM_URL",
            "http://localhost:11434/api/chat"
        )

    def generate_bug_content(self, actions_text):

        prompt = f"""
You are a senior QA engineer.

Generate a Jira bug report in STRICT JSON format.

Rules:
- Output ONLY valid JSON.
- Do NOT add explanations.
- Do NOT add markdown.
- Do NOT add code blocks.
- Do NOT add extra text.
- JSON must contain exactly two keys:
    - summary (string, max 8 words)
    - steps (array of human-readable steps)

Example Output:
{{
  "summary": "Login button not responding",
  "steps": [
    "Navigate to login page",
    "Enter username",
    "Click login button"
  ]
}}

RECORDED AUTOMATION ACTIONS:
{actions_text}
"""

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You output valid JSON only."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": False,
            "options": {
                "temperature": 0,
                "top_p": 0.9,
                "num_predict": 400
            }
        }

        try:
            response = requests.post(
                self.url,
                json=payload,
                timeout=(5, 60)
            )
            response.raise_for_status()

            data = response.json()

            content = data.get("message", {}).get("content", "").strip()

            # Validate JSON before returning
            json.loads(content)

            return content

        except requests.exceptions.Timeout:
            logging.error("LLM timeout error")
            return ""

        except requests.exceptions.RequestException as e:
            logging.error(f"LLM request error: {e}")
            return ""

        except json.JSONDecodeError:
            logging.error("LLM returned invalid JSON")
            return ""

        except Exception as e:
            logging.exception("Unexpected LLM error")
            return ""