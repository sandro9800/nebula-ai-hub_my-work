from openai import OpenAI
from pydantic import BaseModel, Field

import os 
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


class Quiz(BaseModel):
    content: str = Field(description="Assistants output. Question, answer or anything needed.")
    grade: float = Field(description="The grade the user has obrtained so far")


instructions = """
You are the quiz generator chatbot that will generate the questions and also answer all the questions that user has.
"""


messages = []
grade = 0

while True:
    user_text = input("Answer or ask: ")

    if user_text == "exit":
        print(f"your grade is {grade}")
        break

    messages.append({"role" : "user", "content" : user_text})
    
    response = client.responses.parse(
        model="gpt-6-luna",
        input=messages,
        instructions=instructions,
        text_format=Quiz,
    )

    messages.append({"role" : "assistant", "content" : f"This is the content : ' {response.output_parsed.content} ' and This is the grade {response.output_parsed.grade} "})

    event = response.output_parsed
    print(event.content)
    grade = event.grade



    
