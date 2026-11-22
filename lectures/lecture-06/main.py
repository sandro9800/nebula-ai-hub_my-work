
import os
import base64
from pathlib import Path
from datetime import datetime

from dotenv import load_dotenv
from openai import OpenAI


# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env", override=True)

API_KEY = os.getenv("OPENAI_API_KEY", "").strip()

MODEL = "gpt-image-2"

IMAGE_QUALITY = "low"
IMAGE_SIZE = "1024x1024"

OUTPUT_DIR = BASE_DIR / "images"
OUTPUT_DIR.mkdir(exist_ok=True)


# ==========================================
# CONNECT TO OPENAI
# ==========================================

if not API_KEY:
    raise ValueError(
        "OPENAI_API_KEY missing! Check your .env file."
    )

client = OpenAI(api_key=API_KEY)


# ==========================================
# GENERATE IMAGE
# ==========================================

def generate_image(prompt):

    print("\nGenerating image...")
    print("Model:", MODEL)
    print("Quality:", IMAGE_QUALITY)

    try:

        response = client.images.generate(
            model=MODEL,
            prompt=prompt,
            size=IMAGE_SIZE,
            quality=IMAGE_QUALITY,
            output_format="png",
            n=1
        )

        image_base64 = response.data[0].b64_json

        if not image_base64:
            print("No image data received.")
            return

        image_bytes = base64.b64decode(image_base64)

        filename = (
            "image_"
            + datetime.now().strftime("%Y%m%d_%H%M%S")
            + ".png"
        )

        output_path = OUTPUT_DIR / filename

        output_path.write_bytes(image_bytes)

        print("\n================================")
        print("IMAGE GENERATED SUCCESSFULLY!")
        print("================================")
        print("Saved:", output_path)

    except Exception as error:

        print("\nOPENAI API ERROR:")
        print(error)

        message = str(error)

        if "401" in message:
            print("Check your API key.")

        elif "429" in message:
            print("Check your API billing and usage limits.")

        elif "404" in message:
            print("Check whether the selected model is available.")


# ==========================================
# MAIN TERMINAL
# ==========================================

def main():

    print("""
==========================================
          OPENAI IMAGE GENERATOR
==========================================

Model: GPT Image 2
Quality: LOW
Resolution: 1024x1024

Commands:
 /help  - Show commands
 /model - Show current model
 /exit  - Exit

==========================================
""")

    while True:

        try:

            prompt = input("\nYou: ").strip()

            if not prompt:
                continue

            command = prompt.lower()

            if command == "/exit":

                print("\nGoodbye!")
                break

            elif command == "/help":

                print("""
/help  - Show help
/model - Show current model
/exit  - Exit
""")
                continue

            elif command == "/model":

                print("\nProvider: OpenAI")
                print("Model:", MODEL)
                print("Quality:", IMAGE_QUALITY)
                print("Size:", IMAGE_SIZE)
                continue

            elif command.startswith("/"):

                print("Unknown command. Type /help.")
                continue

            generate_image(prompt)

        except KeyboardInterrupt:

            print("\nPress /exit to quit.")

        except EOFError:

            break

    client.close()


# ==========================================
# START
# ==========================================

if __name__ == "__main__":
    main()
