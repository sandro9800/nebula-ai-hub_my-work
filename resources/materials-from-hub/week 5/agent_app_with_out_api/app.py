from fastapi import FastAPI
from messages import messages
from agent import agent_call

app = FastAPI()

@app.get("/")
def root():
    return {"message" : "this is the Fastapi app for only one agent. call /agent"}

@app.get("/messages")
def get_all_messages():
    return messages

@app.get("/agent")
async def text_agent(message):
    messages.append({"role" : "user", "content" : message})
    result = await agent_call(message)
    messages.append({"role" : "assistant", "content" : f"Content : {result.content}, Grade : {result.grade}"})
    return {"Content" : result.content, "Grade" : result.grade}
