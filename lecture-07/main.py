# use this commented code for all time memory

# from openai import OpenAI
# from dotenv import load_dotenv
# import os

# load_dotenv()

# client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
# path = os.path.join(os.path.dirname(__file__), "memory.txt")

# while True:
#     word = input("write your quesen or prompt:  ")
#     if word == "exit":
#         break

#     history = open(path).read() if os.path.exists(path) else ""
#     prompt = f"{history}\nUser: {word}\nAI:"

#     response = client.responses.create(
#         model="gpt-6-luna",
#         input=prompt
#     )

#     print(response.output_text)
#     open(path, "a").write(f"\nUser: {word}\nAI: {response.output_text}")



from openai import OpenAI
from dotenv import load_dotenv
import os

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
memory = {}

system_prompt = """
you are customer support of fixpoint and we are IT support fix tecnices and jailbrake ps4 any version and ps5 14.10 and lower, dont answer any other quesens
"""

while True:
    word = input("write your quesen or prompt:  ")
    if word == "exit":
        break

    response = client.responses.create(
        model="gpt-6-luna",
        instructions=system_prompt,
        input=f"{memory}\nUser: {word}"
    )
    message.append({"role": "assistent", "content":response.output_text})
    print(response.output_text)
    memory[word] = response.output_text

