from fastapi.testclient import TestClient
from app import app, answer, FALLBACK

c = TestClient(app)
assert c.get("/").json()["faqs"] >= 10
for q in ["هل يوجد ماجستير؟", "كم رسوم الساعة", "وين الجامعة", "التخصصات", "في سكن؟", "التسجيل"]:
    assert answer(q) != FALLBACK, q
    print(q, "->", answer(q))
assert answer("مرحبا") == FALLBACK
assert "<Response><Message>" in c.post("/whatsapp-webhook", data={"Body": "منح", "From": "whatsapp:+1"}).text
assert c.get("/meta-webhook?hub.mode=subscribe&hub.verify_token=bad").status_code == 403
print("All tests passed")
