"""Single-process, in-memory demo; all mutation happens on FastAPI event loop."""
from time import monotonic
from uuid import uuid4

sessions = {}
SESSION_TTL = 3600 * 4

def get_session(user_id):
    now = monotonic()
    expired = [k for k, s in sessions.items()
               if now - s["updated"] > SESSION_TTL and not s.get("job")]
    for k in expired:
        del sessions[k]
    s = sessions.setdefault(user_id, {"inputs": {}, "field": None, "offered": {},
                                        "job": None, "result": None, "offer_id": None, "lang": None})
    s["updated"] = now
    return s

def invalidate(s):
    s.update(job=None, result=None, offered={}, offer_id=None)

def start_job(s, kind):
    job = uuid4().hex
    s["job"] = job
    return job

def current_job(uid, job):
    return uid in sessions and sessions[uid].get("job") == job
