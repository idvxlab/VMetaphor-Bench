"""
Model registry for image generation.

Supports local diffusion models (via diffusers) and API-based models (via OpenAI-compatible endpoints).

Environment variables:
    API_BASE: Base URL for API-based models (default: https://api.openai.com/v1)
    API_KEY: API key for API-based models
"""

import os
import base64
from io import BytesIO
from PIL import Image
from openai import OpenAI


class BaseGenerator:
    """Base class for image generators."""

    def generate(self, prompt, **kwargs):
        raise NotImplementedError


class Flux1Generator(BaseGenerator):
    """FLUX.1 diffusion model generator."""

    def __init__(
        self,
        model_path="black-forest-labs/FLUX.1-dev",
        torch_dtype=None,
        device="cuda",
        cpu_offload=False,
        **kwargs,
    ):
        import torch
        from diffusers import FluxPipeline

        self.device = device
        self.pipe = FluxPipeline.from_pretrained(
            model_path,
            torch_dtype=torch_dtype or torch.bfloat16,
        )
        if cpu_offload:
            self.pipe.enable_model_cpu_offload()
        else:
            self.pipe.to(device)

    def generate(
        self,
        prompt,
        num_inference_steps=50,
        guidance_scale=3.5,
        height=1024,
        width=1024,
        seed=None,
        **kwargs,
    ):
        import torch

        if seed is not None:
            generator = torch.Generator(device=self.device).manual_seed(seed)
        else:
            generator = None

        result = self.pipe(
            prompt=prompt,
            num_inference_steps=num_inference_steps,
            guidance_scale=guidance_scale,
            height=height,
            width=width,
            generator=generator,
            **kwargs,
        )
        return result.images[0]


class GPTImage15Generator(BaseGenerator):
    """API-based image generator (OpenAI-compatible endpoint)."""

    def __init__(self, api_key=None, base_url=None, model="gpt-image-1.5-2025-12-16", device="", **kwargs):
        self.device = device
        self.model = os.getenv("GPT_IMAGE_MODEL", model)
        key = api_key or os.getenv("API_KEY") or os.getenv("OPENAI_API_KEY")
        if not key:
            raise ValueError("Set API_KEY or OPENAI_API_KEY for GPT Image.")
        self.client = OpenAI(
            base_url=base_url or os.environ.get("API_BASE", "https://api.openai.com/v1"),
            api_key=key,
        )

    def generate(self, prompt, size="1024x1024", quality="high", **kwargs):
        response = self.client.images.generate(
            model=self.model,
            prompt=prompt,
            size=size,
            quality=quality,
        )
        image_data = base64.b64decode(response.data[0].b64_json)
        return Image.open(BytesIO(image_data))


def load_model(model_name, device=None, **kwargs):
    """Load a generator model by name."""
    registry = {
        "flux1": Flux1Generator,
        "gptimage15": GPTImage15Generator,
    }

    if model_name not in registry:
        raise ValueError(f"Unsupported model: {model_name}. Available: {list(registry.keys())}")

    cls = registry[model_name]
    init_kwargs = dict(kwargs)
    if device is not None:
        init_kwargs["device"] = device

    return cls(**init_kwargs)
