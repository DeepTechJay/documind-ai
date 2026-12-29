# Phase 9 — Backend: a real web API, a database and a web UI 🌐

> **Goal:** put DocuMind's agents behind a real **REST API** (FastAPI) with **login (JWT)**,
> store data with **SQLAlchemy**, and use it from a **Streamlit** web page.
> After this phase DocuMind is a real app you can open in the browser.

**How to study this phase:** read "Core ideas" first. Then do the 3 practice steps. Then run the full app and read `app/api/main.py`, `app/api/auth.py`, `app/database.py` and `ui/app.py` (all short and commented).

```
learning/lessons/phase9_backend/
├── step1_fastapi_basics.py     → a tiny invoice API in 40 lines (port 8001)
├── step2_sqlalchemy_basics.py  → tables as Python classes (ORM) + raw SQL
└── step3_api_client.py         → use DocuMind's REAL API from Python, like a frontend would

app/api/main.py    → the DocuMind REST API (all endpoints)
app/api/auth.py    → login + JWT tokens
app/database.py    → the 3 tables (SQLAlchemy models); SQLite or PostgreSQL
ui/app.py          → the Streamlit web page (Chat / Documents / Invoices / Agent Lab)
ui/style.css       → the look: dark theme, glass cards, 3D cube, neon glow (CSS)
.streamlit/config.toml → Streamlit's colour theme
```

Run the practice steps from the project folder (venv on):
```bash
python -m learning.lessons.phase9_backend.step1_fastapi_basics      # then open http://localhost:8001/docs  (Ctrl+C to stop)
python -m learning.lessons.phase9_backend.step2_sqlalchemy_basics
python -m learning.lessons.phase9_backend.step3_api_client          # needs the real API running (see "Run the full app")
```

---

## 🧠 Core ideas (read these first)

### API
- **What it is:** a way for one program to ask another program to do something.
- **Analogy:** a **waiter**. You (the UI) don't walk into the kitchen (the agents, the database). You tell the waiter, the waiter brings back the food (JSON).
- **Tiny example:** UI sends `POST /chat {"message": "Total unpaid?"}` → API replies `{"answer": "INR 2,46,500", "agent": "sql_agent", ...}`.
- **In DocuMind:** the Streamlit UI, `step3_api_client.py` and the tests all talk to `app/api/main.py`.

### REST + HTTP methods
**REST** = a simple style for APIs: things are **resources** with addresses (URLs), and the **HTTP method** is the verb.

| Method | Meaning | DocuMind example |
|---|---|---|
| `GET` | read | `GET /documents` → list documents |
| `POST` | create / do an action | `POST /documents` → upload; `POST /chat` → ask |
| `PUT` / `PATCH` | update | (not used in DocuMind) |
| `DELETE` | remove | `DELETE /documents/3` |

### HTTP status codes (the result, as a number)
| Code | Meaning | When DocuMind returns it |
|---|---|---|
| **200** | OK | everything worked |
| 201 | Created | step 1's `POST /invoices` |
| 400 | Bad request | unsupported file type (e.g. `.docx`) |
| **401** | Not logged in | no token, wrong token, expired token, wrong password |
| **404** | Not found | `GET /documents/999` |
| 409 | Conflict | approving a document that is not waiting for approval |
| 413 | Too large | upload bigger than 10 MB |
| **422** | Invalid data | body has the wrong shape (e.g. empty `message`, `amount: -5`) |
| 500 | Server error | an unexpected crash (we return a friendly message, details go to the logs) |

💡 Easy memory trick: **2xx = good, 4xx = YOUR mistake (client), 5xx = OUR mistake (server).**

### JSON
- **What it is:** the text format APIs use to send data. Looks like a Python dict: `{"approved": true}`.
- **Why:** every language (Python, JavaScript, Java...) can read it.

---

## Step 1 — FastAPI basics (`step1_fastapi_basics.py`)

**What it is:** FastAPI = a Python library to build APIs. You write normal functions; a decorator gives each one a URL.

```python
class NewInvoice(BaseModel):
    vendor: str = Field(min_length=2)
    amount: float = Field(gt=0)        # must be greater than 0

@app.get("/invoices/{invoice_id}")     # path parameter
def get_invoice(invoice_id: int): ...

@app.post("/invoices", status_code=201)
def create_invoice(body: NewInvoice): ...
```
- `@app.get("/invoices")` with `min_amount: float = 0` → a **query parameter**: `/invoices?min_amount=10000`.
- `invoice_id: int` in the path → FastAPI converts `"1"` to `1` and returns **422** if you send `"abc"`.
- **Pydantic request model** (`NewInvoice`): FastAPI reads the JSON body and checks it against the model. Wrong data → **422 with a clear explanation**, with zero `if` statements from you.
- **Analogy:** a security guard with a checklist at the door. Bad data never reaches your function.
- The "database" here is just a Python dict (lost on restart). Step 2 fixes that.

### `/docs` — free, automatic, clickable documentation
Open http://localhost:8001/docs. FastAPI built this page **from your code** (the OpenAPI standard). Click an endpoint → **Try it out** → **Execute**.

What you'll see when you POST `{"vendor": "ABC", "amount": -5}`:
```json
{"detail": [{"type": "greater_than", "loc": ["body", "amount"],
             "msg": "Input should be greater than 0", "input": -5, "ctx": {"gt": 0.0}}]}
```
Status: **422**. That validation came free from the Pydantic model.

🎤 *Interview:* "FastAPI uses type hints and Pydantic for automatic validation and auto-generated OpenAPI docs. Invalid input gets a 422 before my code runs."

---

## Step 2 — Databases with SQLAlchemy (`step2_sqlalchemy_basics.py`)

### ORM
- **What it is:** an **Object-Relational Mapper**: work with table rows as Python objects instead of writing SQL strings.
- **Analogy:** a translator. You speak Python, the database speaks SQL; the ORM translates.
- **Tiny example:** `Invoice(vendor="ABC", amount=53100)` + `db.add(...)` ⟷ `INSERT INTO invoices ...`

### Session
- **What it is:** one conversation with the database. Changes are **not saved** until `db.commit()`.
- **Analogy:** a shopping cart. You add things; nothing is paid until checkout (`commit`). Commit = a **transaction**: all saved together, or nothing.

The script does **CRUD** (Create, Read, Update, Delete) on an in-memory SQLite database (nothing to install). What you'll see:
```
Unpaid: [('ABC Traders', 53100.0), ('XYZ Logistics', 185000.0)]
By status: [('paid', 1, 12500.0), ('unpaid', 2, 238100.0)]
Raw SQL: [('XYZ Logistics', 185000.0)]
```
(Why only XYZ in the last line? The script marked ABC as paid in the UPDATE step and deleted CloudNet.)

- The last part runs **raw SQL** with `text(...)`. That is exactly what DocuMind's SQL agent does with `run_sql_query` (`09_multi_agent.md`).
- **ORM for the app, raw SQL for the agent:** the app's own code is safer and cleaner with the ORM; the LLM writes plain SQL because that's what it knows best.

### The real tables: `app/database.py`
```python
engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

class Document(Base):   __tablename__ = "documents"   # one row per uploaded file
class Invoice(Base):    __tablename__ = "invoices"    # clean invoice columns
class Contract(Base):   __tablename__ = "contracts"   # clean contract columns
```
| Table | Main columns |
|---|---|
| `documents` | `id, filename, doc_type, classified_by, status, text, extracted_data (JSON), created_at` |
| `invoices` | `document_id → documents.id, invoice_number, vendor_name, invoice_date, due_date, total_amount, currency, payment_status` |
| `contracts` | `document_id → documents.id, title, parties, start_date, end_date, monthly_fee, termination_notice_days, governing_law` |

- Written in **SQLAlchemy 2.0 style**: `Mapped[int]` + `mapped_column(...)`. Type hints describe the columns.
- `status` moves like this: `processing → pending_approval → ready` (or `rejected` / `failed`).
- Resumes and policies have no own table; their data lives in `documents.extracted_data` (JSON).
- `init_db()` creates any missing tables. The API calls it once at startup.
- `pool_pre_ping=True` checks a connection is alive before using it (useful when PostgreSQL restarts).

### SQLite vs PostgreSQL: only the URL changes
| | SQLite (default) | PostgreSQL |
|---|---|---|
| What | A single file: `storage/documind.db` | A real database server (in Docker) |
| Setup | none | `docker compose up -d db` |
| URL | (default in `config.py`) | `postgresql+psycopg://documind:documind@localhost:5433/documind` |
| Good for | learning, tests, demos | many users, production |

To switch to PostgreSQL (needs Docker Desktop running):
1. In the terminal: `docker compose up -d db` (starts only the database container).
2. Open `.env`, find the line `# DATABASE_URL=postgresql+psycopg://...` and **remove the `#`**. Save.
3. Restart the API. The tables are created automatically. Run `python -m scripts.load_samples` again (it's a new, empty database).

🎤 *Interview:* "I used SQLAlchemy 2.0 ORM. Locally it runs on SQLite; in Docker on PostgreSQL. Only `DATABASE_URL` changes, no code."

---

## 🏠 The real API: `app/api/main.py`

| Method | Path | What it does | Login? |
|---|---|---|---|
| GET | `/health` | `{"status": "ok"}`: is the server alive? | public |
| POST | `/auth/token` | username + password (form data) → JWT token | public |
| POST | `/documents` | upload a file → runs **Workflow 1** | 🔒 |
| GET | `/documents` | list documents (newest first) | 🔒 |
| GET | `/documents/{id}` | one document + extracted data + text | 🔒 |
| POST | `/documents/{id}/review` | `{"approved": true/false}` → resumes the paused workflow | 🔒 |
| DELETE | `/documents/{id}` | delete it everywhere (rows, vectors, graph state) | 🔒 |
| GET | `/invoices` | all invoice rows (sorted by due date) | 🔒 |
| POST | `/chat` | `{"message", "thread_id"}` → runs **Workflow 2** (503 if every free model is busy) | 🔒 |
| POST | `/route` | `{"message"}` → which agent WOULD answer + why (guard + supervisor only) | 🔒 |

### Thin endpoints, logic elsewhere
Endpoints are **short**. They check input, call `app/services.py` or `ask()`, and turn Python errors into HTTP codes:
```python
@app.post("/documents/{document_id}/review")
def review(document_id: int, body: ReviewRequest, user: str = Depends(get_current_user)):
    try:
        result = services.review_document(document_id, body.approved)
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))   # no such document
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))   # not waiting for approval
```
- **Why?** The same `services` functions are used by scripts and the MCP server. The API is just one "door" into the app.

### Pydantic request/response models
```python
class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    thread_id: str | None = None      # same id = same conversation (memory)

class ChatResponse(BaseModel):
    answer: str
    agent: str
    thread_id: str
```
- An empty message or a 10,000-character message → **422** automatically. A cheap guardrail against abuse.
- `response_model=ChatResponse` documents the reply shape in `/docs`.

### The chat endpoint and private conversations
```python
thread_id = body.thread_id or uuid.uuid4().hex                     # new conversation if none given
log.info(f"[chat {thread_id[:6]}] {user}: {mask_pii(body.message)[:200]}")
result = ask(body.message, thread_id=f"{user}:{thread_id}")        # users can't read each other's chats
```
- The client gets back a plain `thread_id` and sends it again next time → memory.
- Inside, the id is **prefixed with the username**. Even if user B guesses user A's thread id, B's request becomes `B:<id>`, a different save-slot. 🔒

### Other production touches
- **Upload limit:** files over **10 MB** → `413`. Unsupported types → `400`.
- **Logging middleware:** code that runs around **every** request and logs `POST /chat -> 200 (3.42s)`. Basic monitoring: you see slow or failing endpoints.
- **PII masking in logs:** the chat log line passes the message through `mask_pii()` first, so `priya@example.com` is written as `[EMAIL]`. Private data never lands in log files (`11_evaluation_safety.md`).
- **Global error handler:** any unexpected crash → `500 {"detail": "Something went wrong on the server. Check the logs."}`. The user never sees an ugly stack trace; the full error goes to the log.
- **`lifespan`:** runs once at startup → `init_db()`.

---

## 🔐 Login: `app/api/auth.py`

### Password vs token
- **Password:** proves who you are. Sent **once**, at `POST /auth/token`.
- **Token (JWT):** proves you **already** logged in. Sent with **every** request: `Authorization: Bearer <token>`.
- **Analogy: a wristband at an event.** You show your ID ticket once at the gate (password). You get a wristband (token). Inside, the staff just look at your wristband. It expires at the end of the day (8 hours).

### JWT (JSON Web Token)
Looks like `xxxxx.yyyyy.zzzzz` = **header . data . signature**.
```python
jwt.encode({"sub": username, "exp": now + 8 hours}, settings.jwt_secret, algorithm="HS256")
```
- `sub` = who (the username). `exp` = when it expires.
- **HS256** = the signature is made with our secret key (`JWT_SECRET` in `.env`).
- **Anyone can READ the data** (paste a token at jwt.io). **Nobody can CHANGE it** without breaking the signature. So never put secrets inside a JWT.
- The server needs **no database lookup** to check a token: the signature proves it. This is called **stateless auth**.

### Dependency injection with `Depends`
```python
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")

def get_current_user(token: str = Depends(oauth2_scheme)) -> str:
    payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])   # also checks expiry
    return payload["sub"]          # bad/expired token → HTTPException 401

@app.get("/documents")
def list_documents(user: str = Depends(get_current_user)): ...
```
- **What it is:** you declare "this endpoint **needs** X", and FastAPI gets X for you before running the function.
- **Analogy:** a restaurant kitchen. The chef says "I need chopped onions". A helper prepares them. The chef doesn't care how.
- Here X = "the logged-in user". Add `Depends(get_current_user)` to an endpoint → it's protected. One line.
- `OAuth2PasswordBearer` reads the `Authorization: Bearer ...` header **and** adds the 🔒 **Authorize** button in `/docs`.
- `/auth/token` uses `OAuth2PasswordRequestForm` → login data is sent as **form data** (not JSON), as the OAuth2 standard says.

⚠️ **Demo simplification:** there is one demo user from `.env` (`DEMO_USERNAME` / `DEMO_PASSWORD`). A real app keeps a `users` table with **hashed** passwords (bcrypt/argon2) and a long random `JWT_SECRET`.

---

## 🖥️ The web UI: `ui/app.py` (Streamlit)

- **What it is:** Streamlit turns a Python script into a web page. No HTML or JavaScript.
- **How it works:** every click **re-runs the whole script** top to bottom. `st.session_state` remembers things between re-runs (the token, chat messages, `thread_id`).
- **It does NO AI work.** It only calls the API with `httpx`, exactly like a React or mobile app would.

| Part | What it does | API calls |
|---|---|---|
| Login form | Username/password (pre-filled with the demo user) | `POST /auth/token` → token saved in `session_state` |
| Top of every page | Spinning 3D cube + 4 live numbers (documents, invoices, unpaid ₹, awaiting approval) | `GET /documents`, `GET /invoices` |
| Sidebar **Agent Network** | One card per agent. The agent that answered last **glows** | — |
| 💬 **Chat** tab | 5 **quick-test buttons** (one per agent), chat bubbles + a coloured badge "answered by SQL Agent". **New chat** (sidebar) clears `thread_id` | `POST /chat` |
| 📄 **Documents** tab | Upload + "Process document"; a **⏸️ Waiting for your approval** box with ✅ Approve / ❌ Reject; list of all documents with extracted JSON, text preview, 🗑️ Delete | `POST /documents`, `GET /documents`, `GET /documents/{id}`, `POST /documents/{id}/review`, `DELETE /documents/{id}` |
| 📊 **Invoices** tab | Bar chart "amount by vendor" + the invoice table | `GET /invoices` |
| 🎯 **Agent Lab** tab | Type a message → which agent WOULD answer (+ the supervisor's reason). **Run the full routing test**: 24 labelled messages → accuracy ring + per-agent chart + table of ✅/❌ | `POST /route` |

- If the API returns **401** (token expired), the UI forgets the token and shows the login form again.
- If the API isn't running, you see: `❌ Can't reach the API at http://localhost:8000. Is it running?`

### 🎨 How the "hi-tech" look works (no JavaScript)
- `ui/style.css` is injected with `st.markdown("<style>...</style>", unsafe_allow_html=True)`.
- **3D cube:** 6 square faces, each turned with `rotateY(...)`/`rotateX(...)` and pushed out with `translateZ(46px)`;
  the parent has `transform-style: preserve-3d` and spins with a CSS `@keyframes` animation.
- **3D tilt cards:** on `:hover`, `transform: perspective(900px) rotateX(7deg) rotateY(-7deg)`.
- **Glass cards:** semi-transparent background + `backdrop-filter: blur(14px)` (frosted glass).
- **Grid floor:** a fixed background layer with grid lines, tilted with `perspective(300px) rotateX(45deg)` and moving.
- 💡 Streamlit is great for fast internal tools and demos. For a fully custom product UI, companies usually build a
  **React/Next.js** frontend on top of the **same API**. That's the benefit of separating UI and API.

### Why separate the UI from the logic (the API)?
1. **Many frontends, one backend:** Streamlit today, a React site or mobile app tomorrow, same API.
2. **Security:** API keys and the database live only on the server. The browser never sees them.
3. **Scaling and testing:** you can test the API without a UI (`tests/test_api.py`), and run more API copies if traffic grows.

---

## 🚀 Run the full app locally

**One-time:** load the 9 sample documents (uses the LLM for extraction):
```bash
python -m scripts.load_samples
```
What you'll see (sketched):
```
✅ contract_cloudnet_saas.pdf       -> ready
✅ contract_xyz_logistics.pdf       -> ready
✅ invoice_abc_traders.pdf          -> ready
✅ invoice_cloudnet.pdf             -> ready
⏸️  invoice_xyz_logistics.pdf        -> pending_approval
✅ policy_expense.pdf               -> ready
✅ policy_leave.pdf                 -> ready
✅ resume_priya_sharma.pdf          -> ready
✅ scanned_invoice_greenleaf.png    -> ready
```
The XYZ invoice (INR 1,85,000) is above the threshold, so Workflow 1 **paused**. Approve it later in the UI, or now with:
```bash
python -m scripts.load_samples --approve
```

**Start the app in TWO terminals** (in VS Code: Terminal → New Terminal, twice). In **each** one, first go to the project folder and activate the venv: `source .venv/bin/activate` (Windows: `.\.venv\Scripts\Activate.ps1`)

| Terminal 1: the backend (API) | Terminal 2: the frontend (UI) |
|---|---|
| `uvicorn app.api.main:app --reload` | `streamlit run ui/app.py` |
| Wait for `Application startup complete.` | It opens the browser by itself |

- `--reload` = restart automatically when you save a code file (for development only).

Then open:
1. **http://localhost:8501**: the DocuMind web page. Log in with **admin** / **documind123** (already filled in).
2. Go to **📄 Documents**. If XYZ is still waiting, click **✅ Approve**. Its status becomes ✅ ready.
3. Look at the live numbers at the top: Invoices **4**, Unpaid **₹246,500**. The **📊 Invoices** tab shows the chart and table.
4. Go to **💬 Chat**, click each **quick-test button** (one per agent) and watch the badge + glowing sidebar card. Then try a follow-up: *Which of them is due first?* (memory).
5. Go to **🎯 Agent Lab** → **Run the full routing test** to measure how often the supervisor picks the right agent.
6. **http://localhost:8000/docs**: the API's own page. Click **Authorize** (top right), type `admin` / `documind123`, click **Authorize**, then **Close**. Now try `GET /invoices` → **Try it out** → **Execute**.

In Terminal 1 you'll see the logging middleware working:
```
2026-12-28 10:15:02 | INFO | [chat 3f9c2a] admin: What is the total of unpaid invoices?
2026-12-28 10:15:06 | INFO | POST /chat -> 200 (4.12s)
```

Now, in a **third** terminal, run step 3 (the API must be running):
```bash
python -m learning.lessons.phase9_backend.step3_api_client
```
It logs in, shows that a request **without** the token gets `401`, uploads `policy_leave.pdf`, lists documents, asks two leave questions with the **same `thread_id`** (memory), then deletes its uploaded copy.

Stop everything with **Ctrl+C** in each terminal. To run it all in Docker instead: `13_deployment.md`.

---

## ✍️ Try it yourself (5-minute exercises)

1. In step 1's `/docs`, call `GET /invoices/99`. Which status code? Then `GET /invoices/abc`. Which one now, and why is it different?
2. In step 2, add a 4th invoice (`GreenLeaf`, 8400, unpaid) before the READ part. How do the printed totals change?
3. In `/docs` of the real API, call `GET /documents` **without** clicking Authorize. What do you get?
4. Log in at `/docs`, copy your token from `POST /auth/token`, paste it at https://jwt.io. Find `sub` and `exp`. Could you change `sub` to another user? Why not?
5. In the UI, chat *"My email is test@example.com, what can you do?"*. Look at Terminal 1's log line. What happened to the email?

---

## 🎤 Interview questions (with simple answers)

1. **What is a REST API?** → A way for programs to talk over HTTP. Resources have URLs, HTTP methods are the verbs (GET read, POST create, DELETE remove), replies are JSON.
2. **Difference between 401, 404 and 422?** → 401: you're not logged in (bad/missing token). 404: the thing doesn't exist. 422: your data has the wrong shape (Pydantic validation failed).
3. **Why FastAPI?** → Fast, async-ready, automatic validation with Pydantic, and free interactive docs at `/docs` from type hints.
4. **What is dependency injection in FastAPI?** → Declaring what an endpoint needs with `Depends(...)`. FastAPI runs it first. We protect endpoints with `Depends(get_current_user)`.
5. **How does JWT auth work?** → Log in once with a password, get a signed token with an expiry. Send it in the `Authorization: Bearer` header. The server checks the signature, with no database lookup.
6. **Can someone read or change a JWT?** → Read: yes (it's only encoded, not encrypted). Change: no, the signature breaks. So don't put secrets inside.
7. **What is an ORM and why use it?** → It maps tables to Python classes. Safer (no string-built SQL in app code), cleaner, and database-independent: SQLite and PostgreSQL with the same code.
8. **What is a database session / transaction?** → A session is one conversation with the database. `commit()` saves all changes together (a transaction), or none if something fails.
9. **Why separate the UI from the backend?** → One backend for many frontends, secrets stay on the server, and each part can be tested and scaled on its own.
10. **How do you keep users' chats private?** → Every request is authenticated, and the server prefixes the conversation's `thread_id` with the username, so each user has separate memory.

➡️ Next: `11_evaluation_safety.md`, measuring whether the answers are actually good, and making the app safer.
