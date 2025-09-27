# # backend/main.py
# import os
# import io
# import json
# import requests
# import sqlite3
# from typing import List, Optional
# from fastapi import FastAPI, File, UploadFile, Form, HTTPException
# from fastapi.middleware.cors import CORSMiddleware
# from pydantic import BaseModel
# from sentence_transformers import SentenceTransformer
# import faiss
# from dotenv import load_dotenv
# from datetime import datetime
# import time
# load_dotenv()
# from fastapi import FastAPI
# from pydantic import BaseModel

# app = FastAPI()

# class ChatRequest(BaseModel):
#     user_id: str
#     message: str

# @app.post("/chat/{topic}")
# async def chat(topic: str, request: ChatRequest):
#     return {"reply": f"Got '{request.message}' from {request.user_id} about {topic}"}
# # ===== Config (set these env vars) =====
# # WEB3_STORAGE_TOKEN = os.getenv("WEB3_STORAGE_TOKEN")  # create at web3.storage
# ASI_API_KEY = os.getenv("ASI_API_KEY")                # create at asi1.ai (Fetch.ai)
# ASI_MODEL = os.getenv("ASI_MODEL", "asi1-mini")
# BASE_URL_ASI = "https://api.asi1.ai/v1/chat/completions"
# # ======================================

# app = FastAPI(title="iNFT Agent backend")
# app.add_middleware(
#     CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"]
# )

# # simple SQLite for metadata (demo)
# DB_PATH = "inft_meta.db"
# conn = sqlite3.connect(DB_PATH, check_same_thread=False)
# c = conn.cursor()
# c.execute("""
# CREATE TABLE IF NOT EXISTS infts (
#     id INTEGER PRIMARY KEY AUTOINCREMENT,
#     name TEXT,
#     owner TEXT,
#     tag TEXT,
#     cid TEXT,
#     traits_json TEXT,
#     score REAL DEFAULT 0,
#     created_at TEXT
# )
# """)
# c.execute("""
# CREATE TABLE IF NOT EXISTS feedbacks (
#     id INTEGER PRIMARY KEY AUTOINCREMENT,
#     inft_id INTEGER,
#     rating REAL,
#     comment TEXT,
#     created_at TEXT
# )
# """)
# conn.commit()

# # embeddings model + FAISS index (one index stores all vectors with mapping).
# EMBED_MODEL = SentenceTransformer('all-MiniLM-L6-v2')
# EMBED_DIM = EMBED_MODEL.get_sentence_embedding_dimension()
# # simple single index; in production split or shard per inft
# index = faiss.IndexFlatL2(EMBED_DIM)
# # mapping vector index -> metadata row {inft_id, vector_id, type}
# vector_map = []  # list of dicts with keys: inft_id, meta

# # --------- Pydantic schemas ----------
# class CreateINFTResponse(BaseModel):
#     inft_id: int
#     cid: str

# class ChatRequest(BaseModel):
#     user_id: Optional[str]
#     message: str

# class ChatResponse(BaseModel):
#     reply: str

# # --------- Helpers ----------
# # def upload_to_web3_storage(file_bytes: bytes, filename: str) -> str:
# #     """
# #     Upload using web3.storage HTTP API -> returns CID
# #     Docs: web3.storage. (JS client is more common; here we use HTTP)
# #     """
# #     if not WEB3_STORAGE_TOKEN:
# #         raise HTTPException(status_code=500, detail="Missing WEB3_STORAGE_TOKEN env var")

# #     url = "https://api.web3.storage/upload"
# #     headers = {"Authorization": f"Bearer {WEB3_STORAGE_TOKEN}"}
# #     # multipart/form-data
# #     files = {"file": (filename, file_bytes)}
# #     resp = requests.post(url, headers=headers, files=files)
# #     if resp.status_code not in (200, 202):
# #         raise HTTPException(status_code=500, detail=f"upload failed: {resp.status_code} {resp.text}")
# #     j = resp.json()
# #     cid = j.get("cid") or j.get("value") or j.get("root") or j.get("id")
# #     if not cid:
# #         # some endpoints return 'cid' or the whole body; be permissive
# #         raise HTTPException(status_code=500, detail=f"unexpected response from web3.storage: {j}")
# #     return cid


# def upload_to_web3_storage(file_bytes: bytes, filename: str) -> str:
#     """
#     MOCKED STORAGE:
#     Instead of uploading to Filecoin/web3.storage, just return a fake CID.
#     """
#     ts = int(time.time())
#     # fake CID with filename and timestamp
#     cid = f"mockCID-{filename}-{ts}"
#     return cid
# def create_embeddings_and_store(inft_id: int, texts: List[str]):
#     """Create embeddings for each text chunk and store in FAISS index and vector_map."""
#     embeddings = EMBED_MODEL.encode(texts, show_progress_bar=False)
#     for i, emb in enumerate(embeddings):
#         index.add(emb.reshape(1, -1))
#         vector_map.append({"inft_id": inft_id, "text": texts[i], "created_at": datetime.utcnow().isoformat()})

# def recompute_score(inft_id: int):
#     """Naive score: average of feedback ratings, scaled 0-10. Returns new score."""
#     cur = conn.cursor()
#     cur.execute("SELECT AVG(rating) FROM feedbacks WHERE inft_id=?", (inft_id,))
#     res = cur.fetchone()[0]
#     if res is None:
#         return 0.0
#     score = float(res)
#     # clamp [0,10]
#     if score < 0: score = 0.0
#     if score > 10: score = 10.0
#     cur.execute("UPDATE infts SET score=? WHERE id=?", (score, inft_id))
#     conn.commit()
#     return score

# def call_asi_chat(system_prompt: str, user_message: str, history: List[dict]=None) -> str:
#     """
#     Call ASI:One chat completions API. Uses the OpenAI-compatible chat endpoint.
#     Docs: ASI:One developer docs / chat completions. See docs for details.
#     """
#     if not ASI_API_KEY:
#         raise HTTPException(status_code=500, detail="Missing ASI_API_KEY env var")
#     headers = {
#         "Authorization": f"Bearer {ASI_API_KEY}",
#         "Content-Type": "application/json"
#     }
#     # messages: system -> (optional assistant/user history) -> user
#     messages = []
#     if system_prompt:
#         messages.append({"role": "system", "content": system_prompt})
#     if history:
#         messages.extend(history)
#     messages.append({"role": "user", "content": user_message})

#     payload = {"model": ASI_MODEL, "messages": messages, "max_tokens": 512}
#     r = requests.post(BASE_URL_ASI, headers=headers, json=payload, timeout=30)
#     if r.status_code != 200:
#         raise HTTPException(status_code=500, detail=f"ASI API error {r.status_code}: {r.text}")
#     data = r.json()
#     # match typical response shape: data['choices'][0]['message']['content']
#     try:
#         reply = data["choices"][0]["message"]["content"]
#     except Exception:
#         # fallback to whole JSON
#         reply = json.dumps(data)[:1000]
#     return reply

# def retrieve_relevant_texts(inft_id: int, query: str, k=3):
#     """Simple vector search: embed query, search index, return texts belonging to inft_id."""
#     q_emb = EMBED_MODEL.encode([query])[0].astype('float32')
#     if index.ntotal == 0:
#         return []
#     D, I = index.search(q_emb.reshape(1, -1), min(k, index.ntotal))
#     results = []
#     for idx in I[0]:
#         if idx < len(vector_map) and vector_map[idx]["inft_id"] == inft_id:
#             results.append(vector_map[idx]["text"])
#     return results

# # --------- Endpoints ----------
# @app.post("/create_inft", response_model=CreateINFTResponse)
# async def create_inft(
#     name: str = Form(...),
#     owner: str = Form(...),
#     tag: str = Form(...),
#     file: UploadFile = File(...),
#     traits: str = Form("{}")  # JSON string list of trait descriptions
# ):
#     """
#     Upload personality file to web3.storage, create embeddings from the text,
#     and store metadata. For demo we extract the file text (if .txt) or store raw bytes.
#     """
#     content = await file.read()
#     # upload to web3.storage
#     cid = upload_to_web3_storage(content, file.filename)
#     # store meta
#     cur = conn.cursor()
#     cur.execute(
#         "INSERT INTO infts (name, owner, tag, cid, traits_json, created_at) VALUES (?,?,?,?,?,?)",
#         (name, owner, tag, cid, traits, datetime.utcnow().isoformat())
#     )
#     inft_id = cur.lastrowid
#     conn.commit()

#     # For demo: if file is text, decode and chunk -> embeddings
#     text_chunks = []
#     try:
#         text = content.decode('utf-8')
#         # naive chunking by lines/paragraphs
#         for part in text.split("\n\n"):
#             s = part.strip()
#             if len(s) > 20:
#                 text_chunks.append(s)
#     except Exception:
#         # if not text, create a simple trait-based text for embeddings
#         trait_text = json.loads(traits) if traits else []
#         text_chunks = trait_text if isinstance(trait_text, list) else [str(trait_text)]

#     if text_chunks:
#         create_embeddings_and_store(inft_id, text_chunks)

#     return {"inft_id": inft_id, "cid": cid}

# @app.post("/chat/{inft_id}", response_model=ChatResponse)
# async def chat_with_inft(inft_id: int, req: ChatRequest):
#     # fetch metadata
#     cur = conn.cursor()
#     cur.execute("SELECT name, owner, tag, traits_json FROM infts WHERE id=?", (inft_id,))
#     row = cur.fetchone()
#     if not row:
#         raise HTTPException(status_code=404, detail="iNFT not found")
#     name, owner, tag, traits_json = row
#     traits = json.loads(traits_json) if traits_json else []

#     # retrieve relevant stored chunks
#     retrieved = retrieve_relevant_texts(inft_id, req.message, k=3)
#     persona = f"Persona: name={name}, tag={tag}, traits={traits}. Use these traits when responding."
#     if retrieved:
#         persona += "\nRelevant memory:\n" + "\n---\n".join(retrieved)

#     # call ASI chat
#     reply = call_asi_chat(system_prompt=persona, user_message=req.message)
#     return {"reply": reply}

# @app.post("/feedback/{inft_id}")
# async def submit_feedback(inft_id: int, rating: float = Form(...), comment: str = Form("")):
#     if rating < 0 or rating > 10:
#         raise HTTPException(status_code=400, detail="rating must be 0..10")
#     cur = conn.cursor()
#     cur.execute("INSERT INTO feedbacks (inft_id, rating, comment, created_at) VALUES (?,?,?,?)",
#                 (inft_id, rating, comment, datetime.utcnow().isoformat()))
#     conn.commit()
#     new_score = recompute_score(inft_id)
#     return {"new_score": new_score}

# @app.post("/rent_transfer")
# async def rent_transfer(source_inft: int = Form(...), target_inft: int = Form(...)):
#     """
#     Simple trait transfer: copy vector_map entries from source to target.
#     In production you'd do more sophisticated merging & permissioning & billing.
#     """
#     # verify exists
#     cur = conn.cursor()
#     cur.execute("SELECT id FROM infts WHERE id=?", (source_inft,))
#     if not cur.fetchone():
#         raise HTTPException(status_code=404, detail="source not found")
#     cur.execute("SELECT id FROM infts WHERE id=?", (target_inft,))
#     if not cur.fetchone():
#         raise HTTPException(status_code=404, detail="target not found")

#     # find vectors for source, duplicate them with target id
#     new_texts = [vm["text"] for vm in vector_map if vm["inft_id"] == source_inft]
#     if not new_texts:
#         return {"transferred": 0}
#     create_embeddings_and_store(target_inft, new_texts)
#     return {"transferred": len(new_texts)}

# @app.get("/list_infts")
# def list_infts():
#     cur = conn.cursor()
#     cur.execute("SELECT id, name, owner, tag, cid, traits_json, score, created_at FROM infts ORDER BY id DESC")
#     rows = cur.fetchall()
#     out = []
#     for r in rows:
#         out.append({
#             "id": r[0], "name": r[1], "owner": r[2], "tag": r[3], "cid": r[4],
#             "traits": json.loads(r[5]) if r[5] else [], "score": r[6], "created_at": r[7]
#         })
#     return out

# # Run: uvicorn backend.main:app --reload


# backend/main.py
import os
import io
import json
import requests
import sqlite3
from typing import List, Optional
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer
import faiss
from dotenv import load_dotenv
from datetime import datetime
import time

# Load environment variables
load_dotenv()

# ===== Config =====
ASI_API_KEY = os.getenv("ASI_API_KEY")                # ASI:One API key
ASI_MODEL = os.getenv("ASI_MODEL", "asi1-mini")       # Model name
BASE_URL_ASI = "https://api.asi1.ai/v1/chat/completions"
# ==================

app = FastAPI(title="iNFT Agent backend")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# SQLite for metadata
DB_PATH = "inft_meta.db"
conn = sqlite3.connect(DB_PATH, check_same_thread=False)
c = conn.cursor()
c.execute("""
CREATE TABLE IF NOT EXISTS infts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    owner TEXT,
    tag TEXT,
    cid TEXT,
    traits_json TEXT,
    score REAL DEFAULT 0,
    created_at TEXT
)
""")
c.execute("""
CREATE TABLE IF NOT EXISTS feedbacks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    inft_id INTEGER,
    rating REAL,
    comment TEXT,
    created_at TEXT
)
""")
conn.commit()

# Embeddings + FAISS
EMBED_MODEL = SentenceTransformer('all-MiniLM-L6-v2')
EMBED_DIM = EMBED_MODEL.get_sentence_embedding_dimension()
index = faiss.IndexFlatL2(EMBED_DIM)
vector_map = []  # maps index → metadata

# --------- Schemas ----------
class CreateINFTResponse(BaseModel):
    inft_id: int
    cid: str

class ChatRequest(BaseModel):
    user_id: Optional[str]
    message: str

class ChatResponse(BaseModel):
    reply: str

# --------- Helpers ----------
def upload_to_web3_storage(file_bytes: bytes, filename: str) -> str:
    """
    Mock storage: return a fake CID instead of uploading.
    """
    ts = int(time.time())
    return f"mockCID-{filename}-{ts}"

def create_embeddings_and_store(inft_id: int, texts: List[str]):
    """Create embeddings and store them in FAISS + mapping."""
    embeddings = EMBED_MODEL.encode(texts, show_progress_bar=False)
    for i, emb in enumerate(embeddings):
        index.add(emb.reshape(1, -1))
        vector_map.append({
            "inft_id": inft_id,
            "text": texts[i],
            "created_at": datetime.utcnow().isoformat()
        })

def recompute_score(inft_id: int):
    """Recompute average feedback score (0–10)."""
    cur = conn.cursor()
    cur.execute("SELECT AVG(rating) FROM feedbacks WHERE inft_id=?", (inft_id,))
    res = cur.fetchone()[0]
    score = float(res) if res is not None else 0.0
    score = min(max(score, 0.0), 10.0)  # clamp
    cur.execute("UPDATE infts SET score=? WHERE id=?", (score, inft_id))
    conn.commit()
    return score

def call_asi_chat(system_prompt: str, user_message: str, history: List[dict]=None) -> str:
    """Call ASI chat API."""
    if not ASI_API_KEY:
        raise HTTPException(status_code=500, detail="Missing ASI_API_KEY env var")

    headers = {
        "Authorization": f"Bearer {ASI_API_KEY}",
        "Content-Type": "application/json"
    }
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": user_message})

    payload = {"model": ASI_MODEL, "messages": messages, "max_tokens": 512}
    r = requests.post(BASE_URL_ASI, headers=headers, json=payload, timeout=30)
    if r.status_code != 200:
        raise HTTPException(status_code=500, detail=f"ASI API error {r.status_code}: {r.text}")
    data = r.json()

    try:
        return data["choices"][0]["message"]["content"]
    except Exception:
        return json.dumps(data)[:1000]

def retrieve_relevant_texts(inft_id: int, query: str, k=3):
    """Search stored embeddings for relevant texts."""
    q_emb = EMBED_MODEL.encode([query])[0].astype('float32')
    if index.ntotal == 0:
        return []
    D, I = index.search(q_emb.reshape(1, -1), min(k, index.ntotal))
    results = []
    for idx in I[0]:
        if idx < len(vector_map) and vector_map[idx]["inft_id"] == inft_id:
            results.append(vector_map[idx]["text"])
    return results

# --------- Endpoints ----------
@app.post("/create_inft", response_model=CreateINFTResponse)
async def create_inft(
    name: str = Form(...),
    owner: str = Form(...),
    tag: str = Form(...),
    file: UploadFile = File(...),
    traits: str = Form("{}")
):
    content = await file.read()
    cid = upload_to_web3_storage(content, file.filename)

    cur = conn.cursor()
    cur.execute(
        "INSERT INTO infts (name, owner, tag, cid, traits_json, created_at) VALUES (?,?,?,?,?,?)",
        (name, owner, tag, cid, traits, datetime.utcnow().isoformat())
    )
    inft_id = cur.lastrowid
    conn.commit()

    text_chunks = []
    try:
        text = content.decode('utf-8')
        for part in text.split("\n\n"):
            s = part.strip()
            if len(s) > 20:
                text_chunks.append(s)
    except Exception:
        trait_text = json.loads(traits) if traits else []
        text_chunks = trait_text if isinstance(trait_text, list) else [str(trait_text)]

    if text_chunks:
        create_embeddings_and_store(inft_id, text_chunks)

    return {"inft_id": inft_id, "cid": cid}

@app.post("/chat/{inft_id}", response_model=ChatResponse)
async def chat_with_inft(inft_id: int, req: ChatRequest):
    cur = conn.cursor()
    cur.execute("SELECT name, owner, tag, traits_json FROM infts WHERE id=?", (inft_id,))
    row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="iNFT not found")

    name, owner, tag, traits_json = row
    traits = json.loads(traits_json) if traits_json else []

    retrieved = retrieve_relevant_texts(inft_id, req.message, k=3)
    persona = f"Persona: name={name}, tag={tag}, traits={traits}."
    if retrieved:
        persona += "\nRelevant memory:\n" + "\n---\n".join(retrieved)

    reply = call_asi_chat(system_prompt=persona, user_message=req.message)
    return {"reply": reply}

@app.post("/feedback/{inft_id}")
async def submit_feedback(inft_id: int, rating: float = Form(...), comment: str = Form("")):
    if rating < 0 or rating > 10:
        raise HTTPException(status_code=400, detail="rating must be 0..10")
    cur = conn.cursor()
    cur.execute("INSERT INTO feedbacks (inft_id, rating, comment, created_at) VALUES (?,?,?,?)",
                (inft_id, rating, comment, datetime.utcnow().isoformat()))
    conn.commit()
    new_score = recompute_score(inft_id)
    return {"new_score": new_score}

@app.post("/rent_transfer")
async def rent_transfer(source_inft: int = Form(...), target_inft: int = Form(...)):
    cur = conn.cursor()
    cur.execute("SELECT id FROM infts WHERE id=?", (source_inft,))
    if not cur.fetchone():
        raise HTTPException(status_code=404, detail="source not found")
    cur.execute("SELECT id FROM infts WHERE id=?", (target_inft,))
    if not cur.fetchone():
        raise HTTPException(status_code=404, detail="target not found")

    new_texts = [vm["text"] for vm in vector_map if vm["inft_id"] == source_inft]
    if not new_texts:
        return {"transferred": 0}
    create_embeddings_and_store(target_inft, new_texts)
    return {"transferred": len(new_texts)}

@app.get("/list_infts")
def list_infts():
    cur = conn.cursor()
    cur.execute("SELECT id, name, owner, tag, cid, traits_json, score, created_at FROM infts ORDER BY id DESC")
    rows = cur.fetchall()
    return [
        {
            "id": r[0], "name": r[1], "owner": r[2], "tag": r[3], "cid": r[4],
            "traits": json.loads(r[5]) if r[5] else [], "score": r[6], "created_at": r[7]
        }
        for r in rows
    ]

# To run: python -m uvicorn backend.main:app --reload --port 8000
