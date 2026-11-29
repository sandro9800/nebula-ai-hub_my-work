import os
import base64
from pathlib import Path
from datetime import datetime

from dotenv import load_dotenv
from openai import OpenAI

# folder of this file, used for the .env file and the images folder
BASE_DIR = Path(__file__).resolve().parent

# load the API key from the .env file
load_dotenv(BASE_DIR / ".env", override=True)
API_KEY = os.getenv("OPENAI_API_KEY", "").strip()

# image settings
MODEL = "gpt-image-2"
IMAGE_QUALITY = "low"
IMAGE_SIZE = "1024x1024"

# create the folder where generated images are saved
OUTPUT_DIR = BASE_DIR / "images"
OUTPUT_DIR.mkdir(exist_ok=True)

# stop early if the key is missing
if not API_KEY:
    raise ValueError("OPENAI_API_KEY missing! Check your .env file.")

# connect to OpenAI
client = OpenAI(api_key=API_KEY)

print("OpenAI image generator. Type exit to quit.")

while True:
    prompt = input("\nYou: ").strip()

    # leave the loop when the user types exit
    if prompt.lower() == "exit":
        print("Goodbye!")
        break

    # skip empty input
    if not prompt:
        continue

    print("Generating image...")

    try:
        # ask OpenAI to generate the image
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
            continue

        # decode the image and save it with a timestamp in the name
        image_bytes = base64.b64decode(image_base64)
        filename = "image_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".png"
        output_path = OUTPUT_DIR / filename
        output_path.write_bytes(image_bytes)

        print("Image generated! Saved:", output_path)

    except Exception as error:
        # show the error and a hint for the most common problems
        print("OPENAI API ERROR:", error)
        message = str(error)

        if "401" in message:
            print("Check your API key.")
        elif "429" in message:
            print("Check your API billing and usage limits.")
        elif "404" in message:
            print("Check whether the selected model is available.")

client.close()
