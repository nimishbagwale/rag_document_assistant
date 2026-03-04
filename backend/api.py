import os
import uuid
import json
import shutil
from fastapi import FastAPI, UploadFile, File
from pydantic import BaseModel
from retriever import retrieve_ans
from ingestion_pipeline import process_pdf 
from fastapi.middleware.cors import CORSMiddleware
from fastapi import HTTPException

app = FastAPI()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SESSIONS_DIR = os.path.join(BASE_DIR, "sessions")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",  # Vite default
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs(SESSIONS_DIR, exist_ok=True)

class Query(BaseModel):
    question: str

class RenameSession(BaseModel):
    new_name: str

@app.get("/")
def root():
    return {"message": "Backend is running"}

@app.post("/create_session")
def create_session():
    if not os.path.exists(SESSIONS_DIR):
        os.makedirs(SESSIONS_DIR)

    session_id = f"session_{uuid.uuid4().hex[:8]}"
    session_path = os.path.join(SESSIONS_DIR, session_id)

    os.makedirs(os.path.join(session_path, "uploads"))
    os.makedirs(os.path.join(session_path, "chroma_db"))

    # initialize empty history
    with open(os.path.join(session_path, "history.json"), "w") as f:
        json.dump([], f)

    return {"session_id": session_id}

@app.post("/upload_files/{session_id}")
async def upload_files(session_id: str, file: UploadFile = File(...)):
    session_path = os.path.join(SESSIONS_DIR, session_id)

    if not os.path.exists(session_path):
        print("Error: No such session directory exists!!")
        return {"error": "Invalid Session ID"}
    
    uploads_dir = os.path.join(session_path, "uploads")
    os.makedirs(uploads_dir, exist_ok=True)

    file_location = os.path.join(uploads_dir, file.filename)
    
    with open(file_location,"wb") as f:
        f.write(await file.read())

    try:
        process_pdf(
            pdf_path = file_location,
            persist_directory = os.path.join(session_path, "chroma_db")
        )
    except Exception as e:
        return {"error": str(e)}
    
    return {"message": "File processed and embedded successfully"}

@app.post("/ask/{session_id}")
def ask_question(session_id: str, data: Query):
    session_path = os.path.join(SESSIONS_DIR, session_id)
    if not os.path.exists(session_path):
        raise HTTPException(status_code=404, detail="Session not found")
    
    history_path = os.path.join(session_path, "history.json")
    db_path = os.path.join(session_path, "chroma_db")

    if os.path.exists(history_path):
        with open(history_path, "r") as f:
            history = json.load(f)
    else:
        history = []

    result, updated_history = retrieve_ans(
        query=data.question,
        persist_directory=db_path,
        chat_history=history
    )

    with open(history_path, "w") as f:
        json.dump(updated_history, f, indent=2)

    return {
        "answer": result,
        "history": updated_history
    }

@app.get("/history/{session_id}")
def get_history(session_id: str):
    history_path = os.path.join(SESSIONS_DIR, session_id, "history.json")

    if os.path.exists(history_path):
        with open(history_path, "r") as f:
            history = json.load(f)
    else:
        history = []

    return {"history": history}

@app.get("/list_sessions")
def list_sessions():
    if not os.path.exists(SESSIONS_DIR):
        return {"sessions": []}

    session_ids = sorted(os.listdir(SESSIONS_DIR), reverse=True)

    return {"sessions": session_ids}

@app.get("/files/{session_id}")
def list_files(session_id: str):
    upload_dir = os.path.join(SESSIONS_DIR, session_id, "uploads")
    if not os.path.exists(upload_dir):
        return {"files": []}
    return {"files": os.listdir(upload_dir)}

@app.delete("/delete_session/{session_id}")
def delete_session(session_id: str):
    session_path = os.path.join(SESSIONS_DIR, session_id)

    if not os.path.exists(session_path):
        raise HTTPException(status_code=404, detail="Session not found")

    shutil.rmtree(session_path)

    return {"message": "Session deleted successfully"}

@app.put("/rename_session/{session_id}")
def rename_session(session_id: str, data: RenameSession):
    old_path = os.path.join(SESSIONS_DIR, session_id)

    if not os.path.exists(old_path):
        raise HTTPException(status_code=404, detail="Session not found")

    new_session_id = data.new_name.strip()
    if not new_session_id.startswith("session_"):
        new_session_id = f"session_{new_session_id}"

    new_path = os.path.join(SESSIONS_DIR, new_session_id)

    if os.path.exists(new_path):
        raise HTTPException(status_code=400, detail="Session name already exists")

    try:
        shutil.move(old_path, new_path)
    except PermissionError as e:
        raise HTTPException(status_code=500, detail=f"Permission denied: {e}")

    return {"new_session_id": new_session_id}

@app.delete("/delete_file/{session_id}/{filename}")
def delete_file(session_id: str, filename: str):
    file_path = os.path.join(SESSIONS_DIR, session_id, "uploads", filename)

    if os.path.exists(file_path):
        os.remove(file_path)
        return {"message": "File deleted"}
    else:
        return {"error": "File not found"}