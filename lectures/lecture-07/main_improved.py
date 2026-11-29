from openai import OpenAI
from dotenv import load_dotenv
import os

# load the API key from the .env file
load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# memory of the chat: every question is stored with its answer
memory = {}

# rules for the bot
system_prompt = """
you are customer support of fixpoint and we are IT support fix tecnices and jailbrake ps4 any version and ps5 14.10 and lower, dont answer any other quesens
"""

while True:
    word = input("write your quesen or prompt:  ")

    # leave the loop when the user types exit
    if word == "exit":
        break

    # send the memory and the new question to the model
    response = client.responses.create(
        model="gpt-6-luna",
        instructions=system_prompt,
        input=f"{memory}\nUser: {word}"
    )

    print(response.output_text)

    # remember this question and answer for the next turn
    memory[word] = response.output_text
