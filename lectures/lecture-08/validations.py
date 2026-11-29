# from pydantic import BaseModel

# class User(BaseModel):
#     name: str | None = Field(default=None,description="The name of the use")
#     age: int
#     family_members : list[str]

# user1 = User(NAME = "sandro",age= 15,family_members=["mom" , "grandparants"])
# print(user1)

from openai import OpenAI
from pydantic import BaseModel, Field

import os
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


class Quiz(BaseModel):
    content : str | None = Field(description="ამ გრაფაში შენ წერ კითხვას პასუხს ან ასე შემდეგ")
    grade : float | None = Field(description="ამ გრაფაში უნდა დაწერო ქულა ყოველ ჯერზე")


instructions = """
შენ ხარ  ბოტი რომელიც სვამს შეკითხვებს და იღებს პასუხებს. კითხვები ა ბ ც ებით არ ჩამომიწერო უნდა მიიღო წერილობით პასუხები.
ყოველ ჯერზე ითვლი ქულას (ყველა შეკითხვიდან აღებულ ქულას) და ეუბნები მომხმარებელს. დასვი კითხვები მაქნანებზე.
"""

messages = []
grade = 0

while True:
    user_text = input("Answer or ask: ")

    if user_text == "exit":
        print(f"your grade was {grade} and that is {100 * (grade / 10)} %")
        break

    messages.append({"role" : "user", "content" : user_text})

    response = client.responses.parse(
        model="gpt-6-luna",
        input=messages,
        instructions=instructions,
        text_format=Quiz,
    )

    event = response.output_parsed
    grade = event.grade
    messages.append({"role" : "assistant", "content" : f"Your content was : {event.content} and the grade was: {event.grade}"})

    print(event.content)