"""
llm.py — The conversation layer with the Gemini "brain".

Uses Google Gemini (the free AI Studio API). The model name and API key come
from .env.

This layer does one job: it sends the conversation history to Gemini and gets a
text reply. Extracting the JSON decision from that reply is done by agent.py.
"""

import json
import re
import time


class GeminiBrain:
    def __init__(self, settings):
        self.settings = settings
        self._model = None
        if not settings.gemini_api_key:
            # Without a key no real call can be made; agent.py catches this.
            return
        try:
            import google.generativeai as genai  # type: ignore
            genai.configure(api_key=settings.gemini_api_key)
            self._model = genai.GenerativeModel(settings.gemini_model)
        except Exception as e:
            print(f"[WARN] Could not initialize Gemini: {e}")
            self._model = None

    def is_ready(self):
        return self._model is not None

    def think(self, system_prompt, conversation):
        """
        system_prompt: the fixed instruction
        conversation: [{"role": "agent"/"observation", "text": ...}, ...]
        Returns: Gemini's raw text reply (which should contain a JSON decision).
        """
        if not self.is_ready():
            raise RuntimeError(
                "Gemini is not ready. Is GEMINI_API_KEY set in .env? "
                "Is google-generativeai installed? ('pip install -r requirements.txt')"
            )

        # Flatten the conversation into a single text (to keep it simple and readable).
        parts = [system_prompt, "\n--- CONVERSATION HISTORY ---"]
        for m in conversation:
            label = "AGENT DECISION" if m["role"] == "agent" else "OBSERVATION (tool output)"
            parts.append(f"[{label}]\n{m['text']}")
        parts.append("\n--- NEXT STEP (return JSON only) ---")
        request = "\n\n".join(parts)

        # On the free tier the quota is limited to a few requests per minute. On a
        # 429 we wait the delay the API suggests and retry (at most 3 times).
        last_error = None
        for attempt in range(4):
            try:
                response = self._model.generate_content(request)
                return response.text
            except Exception as e:
                message = str(e)
                if "429" not in message and "ResourceExhausted" not in message \
                        and "quota" not in message.lower():
                    raise  # a non-quota error: re-raise as is
                last_error = e
                match = re.search(r"retry_delay.*?seconds:\s*(\d+)", message, re.S)
                wait = int(match.group(1)) + 2 if match else 30
                # If the suggested wait is hours rather than minutes (e.g. >120s),
                # this means the DAILY quota is exhausted, not the per-minute one;
                # there is no point waiting.
                if wait > 120:
                    raise RuntimeError(
                        f"Gemini DAILY free quota appears to be exhausted "
                        f"(the API says retry in ~{wait // 3600} hours). "
                        f"Fix: use a second API key from another Google account, "
                        f"try a lighter model (e.g. gemini-flash-lite) or wait for "
                        f"the quota to reset. Detail: {last_error}"
                    )
                print(f"[LLM] Quota exceeded (429). Waiting {wait}s... "
                      f"(attempt {attempt + 1}/3)")
                time.sleep(wait)
        raise RuntimeError(
            f"Gemini quota error, retries exhausted: {last_error}"
        )

    @staticmethod
    def extract_json(raw_text):
        """
        The LLM sometimes returns JSON inside a ```json ... ``` block.
        This takes the text between the first { and the last } and tries to parse it.
        """
        text = raw_text.strip()
        if "```" in text:
            # strip the code-block markers
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1:
            raise ValueError(f"No JSON found in LLM reply: {raw_text[:200]}")
        return json.loads(text[start:end + 1], strict=False)
