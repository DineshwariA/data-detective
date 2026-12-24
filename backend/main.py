import io
import time
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from . import db
from .detective import investigate
from .llm import answer

load_dotenv()
app = FastAPI()
asked = []  # timestamps, shared by all visitors to protect your API quota

def check_limit():
    now = time.time()
    asked[:] = [t for t in asked if now - t < 86400]
    if len(asked) >= 200 or sum(now - t < 60 for t in asked) >= 10:
        raise HTTPException(429, "Too many questions right now. Try again later.")
    asked.append(now)

def load(file):
    raw = file.file.read(5_000_001)
    if len(raw) > 5_000_000:
        raise HTTPException(400, "File is over 5 MB. Try a smaller one.")
    try:
        return pd.read_csv(io.BytesIO(raw))
    except Exception:
        raise HTTPException(400, "Couldn't read that file. Upload a comma-separated CSV.")

@app.post("/api/investigate")
def api_investigate(file: UploadFile = File(...)):
    df = load(file)
    return {"rows": len(df), "columns": list(df.columns), "cases": investigate(df)}

@app.post("/api/ask")
def api_ask(file: UploadFile = File(...), question: str = Form(...)):
    check_limit()
    df = load(file)
    try:
        result = answer(df, question)
    except Exception as e:
        print("ask failed:", e)
        raise HTTPException(400, "Couldn't answer that. Check your .env key and model, or rephrase.")
    try:
        db.save({"file": file.filename, "question": question, "time": int(time.time() * 1000), **result})
    except Exception as e:
        print("history not saved:", repr(e))
    return result

def history_call(action):
    try:
        return action()
    except Exception as e:
        print("history failed:", repr(e))
        raise HTTPException(503, "History is unavailable. Check the MySQL lines in .env.")

@app.get("/api/history")
def get_history():
    return history_call(db.latest)

@app.delete("/api/history")
def delete_history():
    history_call(db.clear)
    return {"ok": True}

app.mount("/", StaticFiles(directory=Path(__file__).parent.parent / "frontend", html=True))
