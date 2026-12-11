import os, tempfile, importlib.util
from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from .core import Store
ROOT=Path(__file__).resolve().parents[1]
db=Store(os.getenv("CALLAUDIT_DB",str(ROOT/"data"/"calls.sqlite3")))
app=FastAPI(title="CallAudit AI",version="0.1.0")
class Input(BaseModel):
    title:str=Field(min_length=1,max_length=120)
    transcript:str=Field(min_length=10,max_length=50000)
def audio_ready():
    return os.getenv("CALLAUDIT_ENABLE_AUDIO")=="1" and importlib.util.find_spec("faster_whisper") is not None
@app.get("/api/health")
def health():return {"ok":True,"audio_enabled":audio_ready(),"analysis":"phrase_based","external_crm_connected":False}
@app.get("/api/calls")
def calls():return {"calls":db.list()}
@app.post("/api/calls")
def create(data:Input):
    try:
        call,duplicate=db.create(data.title,data.transcript)
        return {"call":call,"duplicate":duplicate}
    except ValueError as exc:raise HTTPException(422,str(exc))
@app.get("/api/calls/{id}")
def get(id:str):
    try:return db.get(id)
    except KeyError:raise HTTPException(404,"Call not found")
@app.delete("/api/calls/{id}")
def delete(id:str):
    if not db.delete(id):raise HTTPException(404,"Call not found")
    return {"deleted":True}
@app.post("/api/transcribe")
def transcribe(file:UploadFile=File(...)):
    if not audio_ready():raise HTTPException(503,"Optional local Whisper transcription is disabled")
    suffix=Path(file.filename or "").suffix.lower()
    if suffix not in {".wav",".mp3",".m4a",".ogg",".flac"}:raise HTTPException(422,"Unsupported audio type")
    raw=file.file.read(20*1024*1024+1)
    if not raw or len(raw)>20*1024*1024:raise HTTPException(413,"Audio must be 1 byte to 20 MB")
    try:
        from faster_whisper import WhisperModel
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/("audio"+suffix);path.write_bytes(raw)
            model=WhisperModel(os.getenv("CALLAUDIT_MODEL","tiny"),device="cpu",compute_type="int8")
            segments,_=model.transcribe(str(path),vad_filter=True)
            result="\n".join(f"[{s.start:.1f}s] {s.text.strip()}" for s in segments)[:50000]
        return {"transcript":result,"requires_speaker_labels":True,"saved":False}
    except Exception:raise HTTPException(422,"Unable to transcribe audio with the configured local model")
app.mount("/",StaticFiles(directory=str(ROOT/"web"),html=True),name="web")
