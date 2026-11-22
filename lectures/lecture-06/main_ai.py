
import os
import sys
import base64
from pathlib import Path
from datetime import datetime

from dotenv import load_dotenv
from openai import OpenAI
from google import genai


# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=True)

OPENAI_KEY = os.getenv("OPENAI_API_KEY", "").strip()
NVIDIA_KEY = os.getenv("NVIDIA_API_KEY", "").strip()
GEMINI_KEY = os.getenv("GEMINI_API_KEY", "").strip()

IMAGE_MODEL = "gpt-image-2"
IMAGE_QUALITY = "low"
IMAGE_SIZE = "1024x1024"

IMAGE_DIR = BASE_DIR / "images"
IMAGE_DIR.mkdir(exist_ok=True)

SYSTEM_PROMPT = """
You are an intelligent AI coding assistant.

You specialize in:
- Python programming
- JavaScript
- HTML and CSS
- Web development
- Debugging
- Software engineering
- Code reviews

Give direct, useful answers.
Write clean and maintainable code.
Explain important changes.
Use Markdown formatting.
"""


# ==========================================
# PROVIDERS AND MODELS
# ==========================================

MODELS = {
    "openai": {
        "name": "OPENAI",
        "models": [
            "gpt-5-nano",
            "gpt-5-mini",
            "gpt-4.1-mini"
        ]
    },

    "nvidia": {
        "name": "NVIDIA",
        "models": [
            "nvidia/nemotron-3.5-bolt-e4b",
            "moonshotai/kimi-k3.1-pro"
        ]
    },

    "gemini": {
        "name": "GOOGLE GEMINI",
        "models": [
            "gemini-3.8-flash"
        ]
    }
}

provider = "nvidia"
model = MODELS[provider]["models"][0]

openai_client = OpenAI(api_key=OPENAI_KEY) if OPENAI_KEY else None
gemini_client = genai.Client(api_key=GEMINI_KEY) if GEMINI_KEY else None

nvidia_client = (
    OpenAI(
        api_key=NVIDIA_KEY,
        base_url="https://integrate.api.nvidia.com/v1"
    )
    if NVIDIA_KEY else None
)

# Keep separate conversation histories
histories = {
    "openai": [],
    "nvidia": [],
    "gemini": []
}


# ==========================================
# BANNER
# ==========================================

def banner():

    print("""
==========================================
           AI CODING ASSISTANT
==========================================

Chat providers:
- OpenAI
- NVIDIA
- Google Gemini

Image generation:
- OpenAI GPT Image

Type /help for commands.

==========================================
""")


# ==========================================
# ACTIVE CLIENT
# ==========================================

def get_client():

    if provider == "openai":
        return openai_client

    if provider == "nvidia":
        return nvidia_client

    if provider == "gemini":
        return gemini_client

    return None


def show_connection():

    print("\nConnected provider:", MODELS[provider]["name"])
    print("Model:", model)


# ==========================================
# CHANGE MODEL
# ==========================================

def change_model():

    global provider, model

    print("\n========== CHANGE MODEL ==========")

    options = []

    for provider_id, info in MODELS.items():

        for model_id in info["models"]:
            options.append((provider_id, model_id))

    for index, (provider_id, model_id) in enumerate(options, 1):

        print(
            f"{index}. {MODELS[provider_id]['name']} - {model_id}"
        )

    print(f"{len(options) + 1}. Custom model")
    print(f"{len(options) + 2}. Cancel")

    choice = input("\nChoose model: ").strip()

    if not choice.isdigit():
        print("Invalid choice.")
        return

    choice = int(choice)

    if choice == len(options) + 2:
        return

    if choice == len(options) + 1:

        print("\nChoose provider:")
        print("1. OpenAI")
        print("2. NVIDIA")
        print("3. Google Gemini")

        selected = input("Provider: ").strip()

        providers = {
            "1": "openai",
            "2": "nvidia",
            "3": "gemini"
        }

        if selected not in providers:
            print("Invalid provider.")
            return

        new_provider = providers[selected]

        if not get_client_for(new_provider):
            print("API key missing for this provider.")
            return

        custom = input("Enter exact model ID: ").strip()

        if not custom:
            return

        provider = new_provider
        model = custom

    elif 1 <= choice <= len(options):

        new_provider, new_model = options[choice - 1]

        if not get_client_for(new_provider):
            print("API key missing for this provider.")
            return

        provider = new_provider
        model = new_model

    else:
        print("Invalid choice.")
        return

    show_connection()
    print("\nModel switched successfully!")


def get_client_for(provider_id):

    if provider_id == "openai":
        return openai_client

    if provider_id == "nvidia":
        return nvidia_client

    if provider_id == "gemini":
        return gemini_client

    return None


# ==========================================
# CHAT
# ==========================================

def ask_ai(prompt):

    client = get_client()

    if not client:
        print("API key missing for selected provider.")
        return

    messages = histories[provider]

    messages.append({
        "role": "user",
        "content": prompt
    })

    print("\nAI is thinking...\n")

    try:

        if provider == "gemini":

            contents = [
                SYSTEM_PROMPT,
                *[
                    f"{item['role']}: {item['content']}"
                    for item in messages
                ]
            ]

            response = client.models.generate_content(
                model=model,
                contents=contents
            )

            answer = response.text

        else:

            response = client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": SYSTEM_PROMPT
                    },
                    *messages
                ],
                max_completion_tokens=2048
                if provider == "openai"
                else 2048
            )

            answer = response.choices[0].message.content

        if not answer:
            print("No response received.")
            messages.pop()
            return

        print(f"\n{MODELS[provider]['name']}:\n")
        print(answer)

        messages.append({
            "role": "assistant",
            "content": answer
        })

    except Exception as error:

        messages.pop()

        print("\nAPI ERROR:")
        print(error)


# ==========================================
# OPENAI IMAGE GENERATION
# ==========================================

def generate_image(prompt=None):

    if not openai_client:
        print("OPENAI_API_KEY missing from .env")
        return

    if not prompt:
        prompt = input("\nDescribe your image: ").strip()

    if not prompt:
        print("Prompt cannot be empty.")
        return

    print("\nGenerating image with OpenAI...")
    print("Model:", IMAGE_MODEL)
    print("Quality:", IMAGE_QUALITY)

    try:

        response = openai_client.images.generate(
            model=IMAGE_MODEL,
            prompt=prompt,
            size=IMAGE_SIZE,
            quality=IMAGE_QUALITY,
            output_format="png",
            n=1
        )

        image_base64 = response.data[0].b64_json

        if not image_base64:
            print("No image returned.")
            return

        image_bytes = base64.b64decode(image_base64)

        filename = (
            "image_"
            + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            + ".png"
        )

        output_path = IMAGE_DIR / filename

        output_path.write_bytes(image_bytes)

        print("\nIMAGE GENERATED SUCCESSFULLY!")
        print("Saved:", output_path)

    except Exception as error:

        print("\nOPENAI IMAGE ERROR:")
        print(error)

        if "safety system" in str(error).lower():
            print("Try a different, policy-compliant prompt.")

        elif "429" in str(error):
            print("Check your OpenAI API quota and billing.")


# ==========================================
# COMMANDS
# ==========================================

def show_help():

    print("""
==========================================
               COMMANDS
==========================================

/help              Show commands
/model             Show active models
/change-model      Change provider/model
/image             Generate image
/image <prompt>    Generate image directly
/clear             Clear current conversation
/clear-all         Clear all conversations
/history           Show conversation history count
/exit              Exit assistant

==========================================
""")


def show_models():

    print("\nCHAT PROVIDER:", MODELS[provider]["name"])
    print("CHAT MODEL:", model)

    print("\nIMAGE PROVIDER: OPENAI")
    print("IMAGE MODEL:", IMAGE_MODEL)
    print("IMAGE QUALITY:", IMAGE_QUALITY)


def clear_chat():

    histories[provider].clear()
    print("\nCurrent conversation cleared.")


def clear_all():

    for history in histories.values():
        history.clear()

    print("\nAll conversations cleared.")


def show_history():

    print("\nConversation history:")

    for provider_id, history in histories.items():
        print(
            MODELS[provider_id]["name"],
            ":",
            len(history),
            "messages"
        )


# ==========================================
# MAIN
# ==========================================

def main():

    banner()
    show_connection()

    show_help()

    while True:

        try:

            user_input = input("\nYou: ").strip()

            if not user_input:
                continue

            command = user_input.lower()

            if command == "/exit":

                print("\nGoodbye!")
                break

            elif command == "/help":

                show_help()
                continue

            elif command == "/model":

                show_models()
                continue

            elif command == "/change-model":

                change_model()
                continue

            elif command == "/clear":

                clear_chat()
                continue

            elif command == "/clear-all":

                clear_all()
                continue

            elif command == "/history":

                show_history()
                continue

            elif command == "/image" or command.startswith("/image "):

                prompt = user_input[6:].strip()

                generate_image(prompt or None)
                continue

            elif command.startswith("/"):

                print("Unknown command. Type /help.")
                continue

            ask_ai(user_input)

        except KeyboardInterrupt:

            print("\nPress /exit to quit.")

        except EOFError:

            break

    if openai_client:
        openai_client.close()

    if nvidia_client:
        nvidia_client.close()

    if gemini_client:
        gemini_client.close()


# ==========================================
# START
# ==========================================

if __name__ == "__main__":
    main()
