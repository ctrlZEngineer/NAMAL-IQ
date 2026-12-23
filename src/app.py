"""FastAPI routes. Each route is short and calls src/service.py."""

import threading

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from src.auth import Auth
from src.benchmark import run_benchmarks
from src.service import CampusIQ
from src.storage import DATA_FOLDER, PROJECT_FOLDER

STATIC_FOLDER = PROJECT_FOLDER / "static"
IMAGE_TYPES = (".jpg", ".jpeg", ".png", ".webp")


class Question(BaseModel):
    session_id: str = Field(min_length=1, max_length=64)
    question: str = Field(min_length=2, max_length=300)


class Login(BaseModel):
    user_id: str = Field(max_length=64)
    password: str = Field(max_length=128)


class Record(BaseModel):
    question: str = Field(min_length=5, max_length=300)
    answer: str = Field(min_length=2, max_length=2000)
    topic: str = Field(min_length=2, max_length=60)
    keywords: list[str] = Field(max_length=30)
    node: str
    source: str = Field(default="", max_length=300)
    queue_id: int | None = None


def create_app(data_folder=DATA_FOLDER):
    app = FastAPI(title="NAMAL IQ", docs_url=None, redoc_url=None)
    # Only accept requests addressed to this computer.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    app.mount("/static", StaticFiles(directory=STATIC_FOLDER), name="static")

    campus = CampusIQ(data_folder)
    auth = Auth(data_folder / "admin.json")
    lock = threading.Lock()  # one request changes the structures at a time
    app.state.auth = auth

    def require_admin(authorization: str | None = Header(default=None)):
        """Reject admin requests that have no valid login token."""
        token = (authorization or "").removeprefix("Bearer ")
        if not auth.is_valid(token):
            raise HTTPException(401, "Please log in as admin")
        return token

    def change(work):
        """Run an admin change safely and turn errors into messages."""
        with lock:
            try:
                return work()
            except ValueError as error:
                raise HTTPException(400, str(error))
            except KeyError:
                raise HTTPException(404, "That item no longer exists")

    def record_fields(record):
        fields = record.model_dump(exclude={"queue_id"})
        for name in ("question", "answer", "topic"):
            fields[name] = fields[name].strip()
            if not fields[name]:
                raise HTTPException(400, name + " cannot be blank")
        fields["keywords"] = [w.strip().lower() for w in fields["keywords"] if w.strip()]
        return fields

    # ---------- public ----------

    @app.get("/")
    def home():
        return FileResponse(STATIC_FOLDER / "index.html")

    @app.get("/api/info")
    def info():
        images = sorted((STATIC_FOLDER / "images").iterdir())
        with lock:
            records = campus.kb.all_records()
        return {
            "backgrounds": ["/static/images/" + p.name for p in images if p.suffix.lower() in IMAGE_TYPES],
            "topics": sorted({r["topic"] for r in records}),
            "questions": [{"question": r["question"], "topic": r["topic"]} for r in records],
            "places": campus.places,
            "map_note": campus.map_note,
        }

    @app.post("/api/ask")
    def ask(body: Question):
        with lock:
            return campus.ask(body.session_id, body.question.strip())

    @app.get("/api/suggest")
    def suggestions(text: str = ""):
        from src.search import suggest
        with lock:
            return suggest(campus.kb, text[:100])

    # ---------- admin ----------

    @app.post("/api/login")
    def login(body: Login):
        with lock:
            token = auth.login(body.user_id, body.password)
        if token is None:
            raise HTTPException(401, "Wrong ID or password (5 failures lock login for 60 seconds)")
        return {"token": token}

    @app.post("/api/logout")
    def logout(token: str = Depends(require_admin)):
        auth.logout(token)
        return {"ok": True}

    @app.get("/api/admin/state", dependencies=[Depends(require_admin)])
    def admin_state():
        with lock:
            return {
                "records": campus.kb.all_records(),
                "queue": campus.triage.queue.to_list(),
                "priority": campus.triage.by_priority(),
                "history": [{"label": a["label"], "time": a["time"]} for a in campus.history.to_list()],
            }

    @app.post("/api/admin/records", dependencies=[Depends(require_admin)])
    def add_record(body: Record):
        fields = record_fields(body)
        return change(lambda: campus.add_record(fields, body.queue_id))

    @app.put("/api/admin/records/{record_id}", dependencies=[Depends(require_admin)])
    def edit_record(record_id: str, body: Record):
        fields = record_fields(body)
        change(lambda: campus.edit_record(record_id, fields))
        return {"ok": True}

    @app.delete("/api/admin/records/{record_id}", dependencies=[Depends(require_admin)])
    def delete_record(record_id: str):
        change(lambda: campus.delete_record(record_id))
        return {"ok": True}

    @app.delete("/api/admin/queue/{item_id}", dependencies=[Depends(require_admin)])
    def dismiss(item_id: int):
        change(lambda: campus.dismiss(item_id))
        return {"ok": True}

    @app.post("/api/admin/undo", dependencies=[Depends(require_admin)])
    def undo():
        label = change(campus.undo)
        return {"undone": label}

    # ---------- live DSA view ----------

    @app.get("/api/dsa")
    def dsa(session_id: str = ""):
        """Live states for all active data structures."""
        with lock:
            turns = campus.sessions.get(session_id)
            kb = campus.kb
            top = campus.history.peek()
            pending = campus.triage.queue.to_list()
            ranked = campus.triage.by_priority()
            return {
                "Linked List (this chat)": [t["question"] for t in turns.to_list()] if turns else [],
                "Stack (admin undo)": {"size": campus.history.size(), "top": top["label"] if top else None},
                "Queue (unanswered, FIFO)": [i["question"] for i in pending],
                "Min-Heap (triage order)": [[i["priority"], i["question"]] for i in ranked],
                "Hash Table": {"records": kb.records.count, "buckets": len(kb.records.buckets), "longest_chain": kb.records.longest_chain()},
                "BST": {"nodes": kb.by_question.size, "height": kb.by_question.height(), "first_5_in_order": [k for k, _ in kb.by_question.in_order()[:5]]},
                "Trie (prefix 'sc')": [word for word, _ in kb.trie.starts_with("sc")],
            }

    @app.post("/api/benchmark")
    def benchmark():
        return run_benchmarks()

    return app
