# recorder/llm_parser.py

import json
import logging


class LLMParser:

    @staticmethod
    def parse(ai_output: str, fallback_actions: str):
        """
        Safely parse structured LLM output.
        Falls back to raw actions if parsing fails.
        """

        if not ai_output:
            return (
                "Bug detected during automation recording",
                fallback_actions
            )

        try:
            data = json.loads(ai_output)

            summary = data.get("summary", "").strip()
            steps = data.get("steps", [])

            if not summary:
                summary = "Automation detected issue"

            if not isinstance(steps, list) or not steps:
                steps = fallback_actions.split("\n")

            formatted_steps = "\n".join(
                f"{i+1}. {step.strip()}"
                for i, step in enumerate(steps)
                if step.strip()
            )

            return summary, formatted_steps

        except Exception as e:
            logging.exception("LLM parsing failed")

            return (
                "Bug detected during automation recording",
                fallback_actions
            )