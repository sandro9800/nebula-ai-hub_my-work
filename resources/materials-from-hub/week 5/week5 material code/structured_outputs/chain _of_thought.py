from openai import OpenAI
from pydantic import BaseModel

import os 
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


class Step(BaseModel):
    explanation: str
    output: str


class MathReasoning(BaseModel):
    steps: list[Step]
    final_answer: str


response = client.responses.parse(
    model="gpt-6-luna",
    input=[
        {
            "role": "system",
            "content": "You are a helpful math tutor. Guide the user through the solution step by step.",
        },
        {"role": "user", "content": "how can I solve 8x + 7 = -23"},
    ],
    text_format=MathReasoning,
)

math_reasoning = response.output_parsed

print(math_reasoning)


# {
#     "steps": [
#         {
#             "explanation": "Subtract 7 from both sides.",
#             "output": "8x = -30"
#         },
#         {
#             "explanation": "Divide both sides by 8.",
#             "output": "x = -30/8"
#         },
#         {
#             "explanation": "Simplify the fraction.",
#             "output": "x = -15/4"
#         }
#     ],
#     "final_answer": "x = -15/4"
# }