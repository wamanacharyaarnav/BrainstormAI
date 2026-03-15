from fastapi import FastAPI
from pydantic import BaseModel
import requests
import json

from database import SessionLocal, engine
from model import Base, Session, Message, ProjectState
from vector_memory import store_memory, should_store_memory, retrieve_memory
from project_extractor import extract_project_update

Base.metadata.create_all(bind=engine)

app = FastAPI()


SYSTEM_PROMPT = {
    "role": "system",
    "content": """
You are a strict technical mentor helping someone design a project.

Rules:
- Ask 1 to 3 questions
- Do not give full solutions
- Challenge unclear thinking
- Keep responses concise
"""
}


def get_session_messages(db, session_id):

    messages = db.query(Message).filter(
        Message.session_id == session_id
    ).all()

    return [
        {"role": m.role, "content": m.content}
        for m in messages
    ]


def build_project_context(state):

    if not state:
        return ""

    concepts = json.loads(state.concepts or "[]")
    short_features = json.loads(state.short_term_features or "[]")
    long_features = json.loads(state.long_term_features or "[]")
    challenges = json.loads(state.challenges or "[]")

    text = f"""
PROJECT STATE

Goal:
{state.goal}

Difficulty:
{state.difficulty}

Scale:
{state.project_scale}

Concepts:
{", ".join(concepts)}

Short Term Features:
{", ".join(short_features)}

Long Term Features:
{", ".join(long_features)}

Challenges:
{", ".join(challenges)}

Summary:
{state.summary}
"""

    return text


@app.get("/")
def root():
    return {"message": "AI Mentor backend running"}


@app.post("/sessions")
def create_session():

    db = SessionLocal()

    try:

        new_session = Session()

        db.add(new_session)
        db.commit()
        db.refresh(new_session)

        state = ProjectState(session_id=new_session.id)

        db.add(state)
        db.commit()

        return {
            "session": {
                "id": new_session.id,
                "project_name": new_session.project_name,
                "goal": new_session.goal,
                "concepts": [],
                "progress": new_session.progress,
                "challenges": []
            }
        }

    finally:
        db.close()


@app.get("/sessions")
def get_sessions():

    db = SessionLocal()

    sessions = db.query(Session).all()

    result = []

    for s in sessions:

        result.append({
            "id": s.id,
            "project_name": s.project_name,
            "goal": s.goal,
            "concepts": [],
            "progress": s.progress,
            "challenges": []
        })

    db.close()

    return {"sessions": result}


@app.get("/messages/{session_id}")
def get_messages(session_id: int):

    db = SessionLocal()

    msgs = db.query(Message).filter(
        Message.session_id == session_id
    ).all()

    db.close()

    return {
        "messages": [
            {
                "session_id": m.session_id,
                "role": m.role,
                "content": m.content
            }
            for m in msgs
        ]
    }


class ChatRequest(BaseModel):
    session_id: int
    message: str


@app.delete("/sessions/{session_id}")
def delete_session(session_id: int):

    db = SessionLocal()

    try:

        db.query(Message).filter(
            Message.session_id == session_id
        ).delete()

        db.query(ProjectState).filter(
            ProjectState.session_id == session_id
        ).delete()

        db.query(Session).filter(
            Session.id == session_id
        ).delete()

        db.commit()

        return {"status": "deleted"}

    finally:
        db.close()


@app.post("/chat")
def chat(request: ChatRequest):

    db = SessionLocal()

    try:

        # -------------------------
        # store user message
        # -------------------------

        user_msg = Message(
            session_id=request.session_id,
            role="user",
            content=request.message
        )

        db.add(user_msg)
        db.commit()

        # -------------------------
        # store vector memory
        # -------------------------

        try:
            if should_store_memory(request.message):
                store_memory(request.session_id, request.message)
        except Exception as e:
            print("Vector store error:", e)

        # -------------------------
        # retrieve vector memory
        # -------------------------

        memories = []

        try:
            memories = retrieve_memory(
                request.session_id,
                request.message
            )
        except Exception as e:
            print("Memory retrieval error:", e)

        memory_block = ""

        if memories:

            memory_block = "RELEVANT MEMORY\n"

            for m in memories:
                memory_block += f"- {m}\n"

        # -------------------------
        # project state context
        # -------------------------

        state = db.query(ProjectState).filter(
            ProjectState.session_id == request.session_id
        ).first()

        project_context = build_project_context(state)

        # -------------------------
        # chat history
        # -------------------------

        history = get_session_messages(db, request.session_id)

        recent_history = history[-6:]

        # -------------------------
        # build structured prompt
        # -------------------------

        ollama_messages = [SYSTEM_PROMPT]

        if project_context:

            ollama_messages.append({
                "role": "system",
                "content": project_context
            })

        if memory_block:

            ollama_messages.append({
                "role": "system",
                "content": memory_block
            })

        ollama_messages.extend(recent_history)

        # -------------------------
        # call Ollama
        # -------------------------

        try:

            response = requests.post(
                "http://localhost:11434/api/chat",
                json={
                    "model": "llama3.2:latest",
                    "messages": ollama_messages,
                    "stream": False
                },
                timeout=120
            )

            response.raise_for_status()

            data = response.json()

            reply = data["message"]["content"]

        except Exception as e:

            print("Ollama error:", e)

            reply = "The local model failed to respond."

        # -------------------------
        # store AI reply
        # -------------------------

        ai_msg = Message(
            session_id=request.session_id,
            role="assistant",
            content=reply
        )

        db.add(ai_msg)
        db.commit()

        # -------------------------
        # update project state
        # -------------------------

        try:

            if state:

                current_state = {
                    "goal": state.goal,
                    "difficulty": state.difficulty,
                    "project_scale": state.project_scale,
                    "concepts": json.loads(state.concepts or "[]"),
                    "short_term_features": json.loads(state.short_term_features or "[]"),
                    "long_term_features": json.loads(state.long_term_features or "[]"),
                    "challenges": json.loads(state.challenges or "[]"),
                    "summary": state.summary
                }

                update = extract_project_update(
                    current_state,
                    request.message,
                    reply
                )

                if update:

                    state.goal = update.get("goal", state.goal)
                    state.difficulty = update.get("difficulty", state.difficulty)
                    state.project_scale = update.get("project_scale", state.project_scale)

                    state.concepts = json.dumps(update.get("concepts", []))
                    state.short_term_features = json.dumps(update.get("short_term_features", []))
                    state.long_term_features = json.dumps(update.get("long_term_features", []))
                    state.challenges = json.dumps(update.get("challenges", []))

                    state.summary = update.get("summary", state.summary)

                    db.commit()

        except Exception as e:
            print("Project state update error:", e)

        return {"reply": reply}

    except Exception as e:

        print("CHAT ENDPOINT CRASH:", e)

        return {"reply": "Backend error occurred."}

    finally:
        db.close()