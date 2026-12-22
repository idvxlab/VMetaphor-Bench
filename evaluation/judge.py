"""OpenAI-compatible vision judges. Credentials are loaded only for the selected judge."""
import base64
import os
from pathlib import Path

from openai import OpenAI

JUDGES = ("qwen3.5", "gpt5.4", "custom")


class Judge:
    def __init__(self, name):
        self.name = name
        if name == "qwen3.5":
            self.model = os.getenv("VLM_MODEL", "Qwen3.5-27B")
            base = os.getenv("VLM_API_BASE", "http://localhost:8100/v1")
            key = os.getenv("VLM_API_KEY", "empty")
            self.params = {
                "max_tokens": 1024,
                "temperature": 0.6,
                "top_p": 0.95,
                "extra_body": {"top_k": 20, "chat_template_kwargs": {"enable_thinking": False}},
            }
        elif name == "gpt5.4":
            self.model = os.getenv("GPT_JUDGE_MODEL", "gpt-5.4-2026-03-05")
            base = os.getenv("API_BASE", "https://api.openai.com/v1")
            key = os.getenv("API_KEY") or os.getenv("OPENAI_API_KEY")
            if not key:
                raise ValueError("Set API_KEY or OPENAI_API_KEY for the GPT judge.")
            self.params = {"max_completion_tokens": 1024}
        elif name == "custom":
            self.model = os.getenv("CUSTOM_MODEL")
            base = os.getenv("CUSTOM_API_BASE")
            key = os.getenv("CUSTOM_API_KEY", "empty")
            if not self.model or not base:
                raise ValueError("Set CUSTOM_MODEL and CUSTOM_API_BASE for the custom judge.")
            self.params = {}
        else:
            raise ValueError(f"Unknown judge: {name}")
        self.client = OpenAI(base_url=base, api_key=key, max_retries=2, timeout=120)

    def ask(self, image_url, prompt):
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": image_url}},
                {"type": "text", "text": prompt},
            ]}],
            **self.params,
        )
        return (response.choices[0].message.content or "").strip()


def image_url(path):
    from PIL import Image

    with Image.open(path) as image:
        mime = Image.MIME[image.format]
    data = base64.b64encode(Path(path).read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"
