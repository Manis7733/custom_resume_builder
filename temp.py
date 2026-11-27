import os
from dotenv import load_dotenv
from google import genai

load_dotenv()  # reads .env from the current folder

key = os.getenv("LLM_API_KEY")
print("Key loaded:", bool(key))   # should print True

c = genai.Client(api_key=key)
for m in c.models.list():
    print(m.name)