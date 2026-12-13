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


async def agent_call(message):
    
    response = client.responses.parse(
        model="gpt-6-luna",
        input=message,
        instructions=instructions,
        text_format=Quiz,
    )
    
    event = response.output_parsed
    return event



    
