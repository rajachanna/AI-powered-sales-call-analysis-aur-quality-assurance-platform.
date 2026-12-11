"""Deterministic, evidence-linked call review; not a legal or employee performance verdict."""
import re, sqlite3, json, hashlib, uuid
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone

RULES=[
 ("greeting","Opening",10,r"\b(?:hello|hi|good morning|good afternoon|thank you for calling)\b","Open with a clear greeting."),
 ("discovery","Discovery",25,r"\b(?:what are you|what do you|could you tell|can you tell|how can|what is your|what brings|what would|tell me about)\b","Ask an open question about the customer's needs."),
 ("empathy","Acknowledgement",15,r"\b(?:i understand|that makes sense|i appreciate|sorry to hear|thank you for sharing)\b","Acknowledge the customer's concern."),
 ("value","Solution explanation",20,r"\b(?:we can|we offer|our service|our solution|this helps|we provide|the benefit)\b","Explain a relevant solution and its value."),
 ("next_step","Next steps",20,r"\b(?:next step|schedule|follow up|send you|book a|call you back|appointment)\b","Agree on a clear next step."),
 ("close","Closing",10,r"\b(?:thank you|thanks for|have a great|anything else)\b","Close politely and confirm expectations.")
]
OBJECTIONS={"price":r"\b(?:too expensive|cost too much|budget|cheaper|price)\b","timing":r"\b(?:not now|later|no time|too busy|not ready)\b","trust":r"\b(?:not sure|don't trust|do not trust|concerned|guarantee)\b"}
RISKS={"unsupported_promise":r"\b(?:guaranteed results|guaranteed profit|100% guaranteed|zero risk|risk.free)\b","sensitive_request":r"\b(?:password|security code|full card number|social security number|one.time password)\b"}
def analyze(transcript):
    if not isinstance(transcript,str) or not 10<=len(transcript.strip())<=50000:
        raise ValueError("Transcript must contain 10–50,000 characters")
    lines=[]
    for raw in transcript.splitlines():
        if not raw.strip():continue
        m=re.match(r"^\s*(agent|rep|seller|customer|client|caller)\s*:\s*(.*)$",raw,re.I)
        speaker=("agent" if m[1].lower() in ("agent","rep","seller") else "customer") if m else "unknown"
        lines.append({"line":len(lines)+1,"speaker":speaker,"text":m[2].strip() if m else raw.strip()})
    if not lines:raise ValueError("Empty transcript")
    def hits(pattern,role):
        return [{"line":l["line"],"text":l["text"][:400]} for l in lines if l["speaker"]==role and re.search(pattern,l["text"],re.I)][:5]
    checks=[]
    for key,label,weight,pattern,advice in RULES:
        ev=hits(pattern,"agent")
        checks.append({"key":key,"label":label,"weight":weight,"points":weight if ev else 0,"evidence":ev,"coaching":advice})
    objections=[{"type":k,"evidence":e} for k,p in OBJECTIONS.items() if (e:=hits(p,"customer"))]
    flags=[{"type":k,"evidence":e} for k,p in RISKS.items() if (e:=hits(p,"agent"))]
    agent=sum(len(l["text"].split()) for l in lines if l["speaker"]=="agent")
    customer=sum(len(l["text"].split()) for l in lines if l["speaker"]=="customer")
    known=sum(l["speaker"]!="unknown" for l in lines)
    return {"score":sum(c["points"] for c in checks) if agent else None,"checks":checks,"objections":objections,"flags":flags,
      "agent_word_share":round(100*agent/(agent+customer)) if agent+customer else None,
      "speaker_coverage":round(100*known/len(lines)),"line_count":len(lines),
      "coaching":[c["coaching"] for c in checks if not c["evidence"]],
      "method":"phrase-based rubric; human review required","review_required":True,
      "warnings":["Phrase matches are signals, not proof of quality or legal compliance.","Word share is not speaking-time share. Speaker labels are supplied by the user."]+([] if known==len(lines) else ["Unlabeled lines excluded from role-specific checks."])}

class Store:
    def __init__(self,path):
        self.path=str(path);Path(path).parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as c:
            c.execute("CREATE TABLE IF NOT EXISTS calls(id TEXT PRIMARY KEY,title TEXT,transcript TEXT,hash TEXT UNIQUE,report TEXT,created_at TEXT)")
    @contextmanager
    def connect(self):
        c=sqlite3.connect(self.path,timeout=10);c.row_factory=sqlite3.Row
        try:
            with c:yield c
        finally:c.close()
    def create(self,title,transcript):
        title=title.strip()
        if not title or len(title)>120:raise ValueError("Title must be 1–120 characters")
        transcript=transcript.strip();report=analyze(transcript)
        digest=hashlib.sha256(transcript.encode()).hexdigest()
        with self.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            old=c.execute("SELECT id FROM calls WHERE hash=?",(digest,)).fetchone()
            if old:return self.get(old["id"]),True
            id=uuid.uuid4().hex
            c.execute("INSERT INTO calls VALUES(?,?,?,?,?,?)",(id,title,transcript,digest,json.dumps(report),datetime.now(timezone.utc).isoformat()))
        return self.get(id),False
    def get(self,id):
        with self.connect() as c:r=c.execute("SELECT * FROM calls WHERE id=?",(id,)).fetchone()
        if not r:raise KeyError(id)
        d=dict(r);d["report"]=json.loads(d["report"]);return d
    def list(self):
        with self.connect() as c:rows=c.execute("SELECT id,title,report,created_at FROM calls ORDER BY created_at DESC LIMIT 200").fetchall()
        return [{**dict(r),"report":json.loads(r["report"])} for r in rows]
    def delete(self,id):
        with self.connect() as c:return c.execute("DELETE FROM calls WHERE id=?",(id,)).rowcount>0
