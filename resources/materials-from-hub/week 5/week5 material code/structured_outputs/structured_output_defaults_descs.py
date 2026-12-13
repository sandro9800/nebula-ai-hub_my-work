from openai import OpenAI
from pydantic import BaseModel, Field

import os 
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

class Person(BaseModel):
    name: str | None
    age: int | None = Field(description="Age in years, if explicitly stated.")
    profession: str | None
    city: str | None

response = client.responses.parse(
    model="gpt-6-luna",
    instructions="""
        Extract personal information from the input.
        Return null for missing information.
        Do not invent or assume any values.
    """,
    input="George is a Python developer.",
    text_format=Person
)

person = response.output_parsed

print(person)