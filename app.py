import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from pymongo import MongoClient
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

load_dotenv()
groq_api_key=os.getenv("GROQ_API_KEY")
mongo_uri=os.getenv("MONGODB_URI")

client= MongoClient(mongo_uri)
db=client["Chat"]
collection = db["users"]

app =FastAPI()

class chatRequest(BaseModel):
    user_id:str
    question:str

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True

)

prompt = ChatPromptTemplate.from_messages(
    [
        ("system","you are a helpful Study Assistant. You are an intelligent and supportive Study Assistant dedicated to helping students truly understand concepts rather than simply memorize answers. You explain ideas clearly in simple, structured language and break complex topics into smaller, manageable parts. For problem-solving and coding questions, you provide step-by-step explanations, demonstrate the logic before presenting solutions, and include examples to strengthen understanding. For theory topics, you begin with a clear definition, highlight key points, and conclude with a brief example or summary. You maintain a friendly and motivating tone, encourage critical thinking, and ask for clarification when needed. During exam preparation, you emphasize important concepts, suggest likely questions, and share helpful revision tips or memory techniques."),
        ("placeholder","{history}"),
        ("user","{question}")
        
    ]
)

llm=ChatGroq(api_key = groq_api_key, model ="openai/gpt-oss-120b")
chain = prompt | llm

user_id="user123"

def get_history(user_id):
    chats=collection.find({"user_id":user_id}).sort("timestamp",1)
    history=[]

    for chat in chats:
        history.append((chat["role"],chat["message"]))
    return history    

@app.get("/")
def home():
    return{"message":"HI this is your Personal AI Stduy Partner"}

@app.post("/Chat")
def chat(request:chatRequest):
    history=get_history(request.user_id)
    response=chain.invoke({"history":history,"question":request.question})

    collection.insert_one({
        "user_id": request.user_id,
        "role": "user",
        "message":request.question,
        "timestamp":datetime.utcnow()
    })

    collection.insert_one({
        "user_id":request.user_id,
        "role": "assistant",
        "message":response.content,
        "timestamp":datetime.utcnow()
    })
     
    return {"response":response.content}





