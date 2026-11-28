#!/usr/bin/env python3
"""Improved Image Generator - Lecture 06.

A production-ready image generation CLI with proper error handling,
configuration management, and async support.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from pathlib import Path

from providers import get_provider, register_provider
from providers.openai import OpenAIProvider
from config import get_image_config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# Register providers
register_provider(OpenAIProvider())


async def generate_image(
    prompt: str,
    model: str | None = None,
    size: str | None = None,
    quality: str | None = None,
    output_dir: Path | None = None,
) -> Path:
    """Generate an image and save to file."""
    config = get_image_config()
    
    provider = get_provider("openai")
    if not provider:
        raise RuntimeError("OpenAI provider not registered")
    
    # Validate provider supports image generation
    if not hasattr(provider, "generate_image"):
        raise RuntimeError("Selected provider does not support image generation")
    
    # Use config defaults
    model = model or config.model
    size = size or config.size
    quality = quality or config.quality
    output_dir = output_dir or config.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    
    logger.info(f"Generating image with {model} ({size}, {quality})")
    logger.debug(f"Prompt: {prompt}")
    
    try:
        image_bytes = await provider.generate_image(
            prompt=prompt,
            model=model,
            size=size,
            quality=quality,
        )
    except Exception as e:
        logger.error(f"Generation failed: {e}")
        raise
    
    # Generate filename with timestamp
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"image_{timestamp}.png"
    output_path = output_dir / filename
    
    output_path.write_bytes(image_bytes)
    logger.info(f"Image saved to {output_path}")
    
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Improved Image Generator - Lecture 06",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python image_generator.py "A cyberpunk city at night"
  python image_generator.py "Sunset over mountains" --size 1536x1024 --quality high
  python image_generator.py "Portrait of a cat" --model gpt-4o --output ./my_images
        """,
    )
    parser.add_argument("prompt", help="Image description prompt")
    parser.add_argument("--model", default=None, help="Model to use (default: from config)")
    parser.add_argument("--size", choices=["1024x1024", "1536x1024", "1024x1536"], default=None)
    parser.add_argument("--quality", choices=["low", "medium", "high"], default=None)
    parser.add_argument("--output", type=Path, default=None, help="Output directory")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")
    
    args = parser.parse_args()
    
    if args.verbose:
        logger.setLevel(logging.DEBUG)
    
    # Validate prompt
    if not args.prompt or not args.prompt.strip():
        parser.error("Prompt cannot be empty")
    
    try:
        output_path = asyncio.run(generate_image(
            prompt=args.prompt.strip(),
            model=args.model,
            size=args.size,
            quality=args.quality,
            output_dir=args.output,
        ))
        print(f"\n✓ Success! Image saved to: {output_path}")
        return 0
    except KeyboardInterrupt:
        logger.warning("Interrupted by user")
        return 130
    except Exception as e:
        logger.error(f"Failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
