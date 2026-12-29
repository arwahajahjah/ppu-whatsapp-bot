import csv, os, re, sqlite3, tempfile
from pathlib import Path
import requests
from fastapi import BackgroundTasks, FastAPI, Form, Request, Response
from twilio.twiml.messaging_response import MessagingResponse
from whoosh.fields import ID, TEXT, Schema
from whoosh.index import create_in
from whoosh.qparser import MultifieldParser, OrGroup

HERE = Path(__file__).parent
FALLBACK = "عذرًا، لم أجد جوابًا لسؤالك 🙏\nجرّب مثلًا: كيف أقدم طلب التحاق؟ / كم رسوم الساعة؟ / هل يوجد ماجستير؟\nأو زر موقع الجامعة: https://www.ppu.edu"
STOP = set("ما هي هو هل كيف متى في من على عن مع يوجد توجد كم يا انا بدي اريد جامعه".split())

def normalize(text):
    text = re.sub(r"[\u064B-\u0652\u0640]", "", text.lower())
    text = text.translate(str.maketrans("أإآةى", "اااهي"))
    words = []
    for w in re.findall(r"\w+", text):
        w = re.sub(r"^(وال|بال|لل|ال)(?=\w{2})", "", w)
        if w not in STOP:
            words.append(w)
    return " ".join(words)

def build():
    # SQLite stores the FAQs; Whoosh indexes them for search
    db = sqlite3.connect(":memory:", check_same_thread=False)
    db.execute("CREATE TABLE faqs(id INTEGER PRIMARY KEY, question TEXT, keywords TEXT, answer TEXT)")
    with open(HERE / "faqs.csv", encoding="utf-8-sig", newline="") as f:
        db.executemany("INSERT INTO faqs(question,keywords,answer) VALUES(:question,:keywords,:answer)", csv.DictReader(f))
    ix = create_in(tempfile.mkdtemp(), Schema(id=ID(stored=True), text=TEXT))
    writer = ix.writer()
    for i, q, k in db.execute("SELECT id,question,keywords FROM faqs"):
        writer.add_document(id=str(i), text=normalize(q + " " + k))
    writer.commit()
    return db, ix

db, ix = build()

def answer(message):
    query = normalize(message)
    if query:
        with ix.searcher() as s:
            hits = s.search(MultifieldParser(["text"], ix.schema, group=OrGroup).parse(query), limit=1)
            if hits:
                return db.execute("SELECT answer FROM faqs WHERE id=?", (hits[0]["id"],)).fetchone()[0]
    return FALLBACK

def send_meta(to, text):
    r = requests.post(f"https://graph.facebook.com/{os.getenv('GRAPH_VERSION', 'v23.0')}/{os.environ['META_PHONE_ID']}/messages",
                      headers={"Authorization": f"Bearer {os.environ['META_TOKEN']}"},
                      json={"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": text}}, timeout=20)
    print("Meta send:", r.status_code, r.text[:300], flush=True)

app = FastAPI()

@app.get("/")
def health():
    return {"status": "ok", "faqs": db.execute("SELECT COUNT(*) FROM faqs").fetchone()[0]}

@app.get("/meta-webhook")
def verify(request: Request):
    p, token = request.query_params, os.getenv("META_VERIFY_TOKEN")
    if token and p.get("hub.mode") == "subscribe" and p.get("hub.verify_token") == token:
        return Response(p.get("hub.challenge", ""), media_type="text/plain")
    return Response(status_code=403)

@app.post("/meta-webhook")
async def meta(request: Request, tasks: BackgroundTasks):
    data = await request.json()
    for entry in data.get("entry", []):
        for change in entry.get("changes", []):
            for m in change.get("value", {}).get("messages", []):
                if m.get("type") == "text":
                    tasks.add_task(send_meta, m["from"], answer(m["text"]["body"]))
    return {"status": "received"}

@app.post("/whatsapp-webhook")  # Twilio Sandbox (the book's version)
def twilio_webhook(Body: str = Form(""), From: str = Form("")):
    reply = MessagingResponse()
    reply.message(answer(Body))
    return Response(str(reply), media_type="application/xml")
