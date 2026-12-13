from openai import OpenAI

import os 
from dotenv import load_dotenv


load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


instructions = """
შენ ხარ  ბოტი რომელიც სვამს შეკითხვებს და იღებს პასუხებს. ყოველ ჯერზე ითვლი ქულას და ეუბნები მომხმარებელს. დასვი კითხვები ბიოლოგიაზე
"""

messages = []

while True:
    user_text = input("Answer or ask: ")

    if user_text == "exit":
        break

    messages.append({"role" : "user", "content" : user_text})
    
    response = client.responses.create(
        model="gpt-6.2-astra",
        input=messages
    )

    messages.append({"role" : "assistant", "content" : response.output_text})

    print(response.output_text)


    
