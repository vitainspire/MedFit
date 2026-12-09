# 18a. "New conversation" in the doctor chat (plan, 2 Dec 2026)

Status: **built 2026-12-07, committed, and checked on screen 2026-12-08**
(New chat, opening an older chat, the list after a reload). Part of fix 18
(the agentic chat, `18_agentic_chat.md`). Built with "New chat" as the
button's name.

## Why

A doctor has one conversation per patient, forever: the conversation ID is
`doctor:{doctor_id}:{patient_id}`, and the agent sees the last 6 questions
of it. If a conversation goes wrong, it stays wrong: on 2 Dec P2's chat
filled up with the AI "correcting" its earlier answers, the model copied
that pattern in every later answer, and the only way out was deleting the
chat from the database by hand (`WORK_SUMMARY_2026-12-02.md`, section 4).

A "New conversation" button starts a fresh one. **Nothing is deleted:** the
old conversation stays in the database, just no longer shown. For a medical
tool, what the AI told a doctor should be kept for review.

## How it works

- A new table `chat_threads` in the temp DB (schema `agent_tmp`): one row
  per conversation a doctor started with "New conversation".
- The **current** conversation for a doctor and a patient is the newest row.
  No row: the first conversation, with today's ID `doctor:{doctor}:{patient}`,
  so every existing chat keeps working unchanged.
- "New conversation" adds a row with a fresh ID: today's ID plus 8 random
  characters, e.g. `doctor:4d9b…:069d…:a1b2c3d4`.
- Everything that uses the conversation ID asks for the current one:
  `run_turn` (the agent's memory and the saved messages) and
  `GET /chat/history` (what the screen shows). A new ID means LangGraph's
  memory starts empty on its own: nothing to clear.
- The old conversation's rows (`messages`, `checkpoint*`) are never touched.

## The table

| Column | Type | What |
|---|---|---|
| `id` | integer, auto | Also the order: the highest is the newest |
| `doctor_id` | text (36) | The doctor |
| `patient_id` | text (36) | The patient |
| `thread_id` | text (128), unique | The conversation ID used by `messages` and the checkpointer |
| `started_at` | timestamp | When the doctor pressed "New conversation" |

The backend creates it on start (`store/seed.py` `init_store()` runs
`create_all`) and turns on RLS for it like every other table. **No SQL to
run by hand.**

**Why an integer `id`:** two conversations started in the same millisecond
would have the same `started_at`, so the order would be a guess. An
auto-number never ties.

## Build steps

Run the tests after each step (`.venv\Scripts\python -m pytest -q` from
`backend/`). There are 720 now.

### 1. The table: `backend/store/models.py`

Add after `CrossedCondition` (`Index` is already imported):

```python
class ChatThread(Base):
    """Fix 18a (2026-12-03): a conversation a doctor started with "New
    conversation". The newest row per doctor and patient is the current
    conversation; older ones are kept for review, no longer shown. No row:
    the first conversation, ID doctor:{doctor}:{patient} (store.threads)."""
    __tablename__ = "chat_threads"
    __table_args__ = (Index("ix_chat_threads_doctor_patient", "doctor_id", "patient_id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    doctor_id: Mapped[str] = mapped_column(String(36))
    patient_id: Mapped[str] = mapped_column(String(36))
    thread_id: Mapped[str] = mapped_column(String(128), unique=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
```

### 2. The logic: new file `backend/store/threads.py`

```python
"""The doctor chat's conversations (fix 18a). "New conversation" starts a
fresh one; the old one is kept (its messages and the agent's memory stay in
the database), just no longer shown."""
from __future__ import annotations

from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from store.models import ChatThread


def first_thread(patient_id: str, doctor_id: str) -> str:
    """The conversation before any "New conversation" (the ID used before fix 18a)."""
    return f"doctor:{doctor_id}:{patient_id}"


def current(db: Session, patient_id: str, doctor_id: str) -> str:
    """The doctor's current conversation about the patient: the newest one started, else the first."""
    row = db.scalars(select(ChatThread).where(ChatThread.doctor_id == doctor_id, ChatThread.patient_id == patient_id)
                     .order_by(ChatThread.id.desc())).first()
    return row.thread_id if row else first_thread(patient_id, doctor_id)


def start_new(db: Session, patient_id: str, doctor_id: str) -> str:
    """Start a new conversation and return its ID. Nothing else changes."""
    thread = f"{first_thread(patient_id, doctor_id)}:{uuid4().hex[:8]}"
    db.add(ChatThread(doctor_id=doctor_id, patient_id=patient_id, thread_id=thread))
    db.flush()
    return thread
```

### 3. The tests: new file `backend/tests/test_threads.py`

```python
"""Fix 18a: "New conversation" (store/threads.py), on the in-memory database."""
from sqlalchemy import func, select

from store import threads
from store.models import ChatThread, Message


def test_the_first_conversation_keeps_the_old_id(db):
    assert threads.current(db, "p1", "d1") == "doctor:d1:p1"


def test_a_new_conversation_becomes_the_current_one(db):
    new = threads.start_new(db, "p1", "d1")
    assert new.startswith("doctor:d1:p1:") and len(new) == len("doctor:d1:p1:") + 8
    assert threads.current(db, "p1", "d1") == new


def test_the_newest_wins(db):
    threads.start_new(db, "p1", "d1")
    second = threads.start_new(db, "p1", "d1")  # same moment: the auto-number decides
    assert threads.current(db, "p1", "d1") == second


def test_other_doctors_and_patients_are_not_affected(db):
    threads.start_new(db, "p1", "d1")
    assert threads.current(db, "p1", "d2") == "doctor:d2:p1"
    assert threads.current(db, "p2", "d1") == "doctor:d1:p2"


def test_the_old_conversation_is_kept(db):
    db.add(Message(thread_id="doctor:d1:p1", mode="doctor", patient_id="p1", doctor_id="d1",
                   role="user", content="Can he do Glute Bridge?"))
    db.flush()
    threads.start_new(db, "p1", "d1")
    assert db.scalar(select(func.count()).select_from(Message).where(Message.thread_id == "doctor:d1:p1")) == 1
    assert db.scalar(select(func.count()).select_from(ChatThread)) == 1
```

Expected: 725 pass.

### 4. Use the current conversation: `backend/agent/main.py`

Add the import:

```python
from store import threads as thread_store
```

Replace `thread_id()` with:

```python
def thread_id(patient_id: str, doctor_id: str) -> str:
    """The doctor's current conversation about the patient (fix 18a: "New
    conversation" starts another; the old one is kept)."""
    with session() as db:
        return thread_store.current(db, patient_id, doctor_id)
```

`run_turn` and `GET /chat/history` (in `app/main.py`) both already call
`thread_id()`, so both now use the current conversation. Nothing else to
change there.

### 5. The endpoint: `backend/app/main.py`

Add the import:

```python
from store import threads as thread_store
```

Add after `chat_history()`:

```python
class NewChatIn(BaseModel):
    patient_id: str
    doctor_id: str = Field(min_length=1)


@app.post("/chat/new", status_code=201)
def new_chat(body: NewChatIn):
    """Start a new conversation about this patient (fix 18a). The current one
    is kept in the database, just no longer shown."""
    with session() as db:
        return {"thread_id": thread_store.start_new(db, body.patient_id, body.doctor_id)}
```

Add a row to the API table in `README.md`:
`| POST /chat/new | {patient_id, doctor_id} → starts a new conversation; the old one is kept, no longer shown |`

### 6. The button: `frontend/src/App.jsx`, in `Chat`

Add this function above `return (`:

```jsx
  // Fix 18a: a fresh conversation. The old one stays in the database, no longer shown.
  async function newConversation() {
    if (!window.confirm("Start a new conversation? The current one is kept but no longer shown.")) return;
    try {
      await api("POST", "/chat/new", { patient_id: patientId, doctor_id: doctor.id });
      setMessages([]);
    } catch (err) {
      setMessages((m) => [...m, { role: "error", content: err.message }]);
    }
  }
```

In the chat header, after `Dr. {doctor.name} asking about patient #…`, add:

```jsx
        {" · "}
        <button className="link small" onClick={newConversation} disabled={busy || messages.length === 0}>
          New conversation
        </button>
```

Disabled while the agent is thinking, and when the chat is already empty.

### 7. Try it on screen

Restart the backend (the table is created on start), reload the page.

1. P2 (`069d26fe-5bd8-4020-8fbe-5d473d44ce83`): the chat shows today's 4
   questions. Press **New conversation**, confirm: the chat is empty.
2. Ask "Can he do Glute Bridge?": answered, "Looked up: Glute Bridge check".
3. Ask "What did I ask you before?": the agent shouldn't know the old
   conversation (new memory).
4. Reload the page: only the new conversation shows.
5. Read-only check (I can run it): `chat_threads` has 1 row for P2; the old
   conversation's `messages` rows are still there, under the old ID.

## Not in this step

- **Seeing old conversations** (a list to open a past one): later, if the
  doctors ask for it. The data is kept, so it can be added any time.
- **Deleting conversations:** never from the screen.

## Files

- New: `backend/store/threads.py`, `backend/tests/test_threads.py`.
- Changed: `backend/store/models.py`, `backend/agent/main.py`,
  `backend/app/main.py`, `frontend/src/App.jsx`, `README.md`, and
  `DATA_FLOW.md` section 7 (add the `chat_threads` row to the table list).
