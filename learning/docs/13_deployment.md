# Phase 12 — Deployment: Docker, CI and a free live URL 🚀

> **Goal:** package DocuMind so it runs **the same way everywhere** (your laptop, a friend's laptop,
> a free cloud server), let a robot **test every push**, and get a **public link** for your resume.

**How to study this phase:** read each section → open the file it talks about (they are short and
commented) → run the commands. You need **Docker Desktop** running.

```
Dockerfile                          → recipe for the DocuMind "box" (image)
.dockerignore                       → files that must NOT go into the box (.env, .venv ...)
scripts/start.sh                    → what the box runs when it starts (API + UI)
docker-compose.yml                  → start DocuMind + PostgreSQL together, one command
.gitattributes                      → keeps start.sh with Linux line endings
.github/workflows/ci.yml            → robot that runs ruff + tests on every push
.github/workflows/deploy-hf-space.yml → button that deploys to a free Hugging Face Space
```

---

## 1. Docker in plain words 🐳

**What it is:** a way to pack an app **with everything it needs** (Linux, Python, packages, code)
into one box that runs the same on any computer.

**Analogy:** a **tiffin box**. You cook at home, pack the full meal, and it tastes the same
wherever it's opened. No "but it worked on my machine!" 😅

| Word | Simple meaning | Analogy |
|---|---|---|
| **Image** | The packed box (read-only recipe result) | A sealed tiffin |
| **Container** | A running copy of an image | Opening and eating from the tiffin |
| **Dockerfile** | Step-by-step recipe to build the image | The recipe card |
| **Volume** | A folder that survives when a container is deleted | A fridge outside the tiffin |
| **Port** | A numbered door into the container | Flat number in a building |
| **docker compose** | Start several containers together | Ordering a full thali, not one dish |

🎤 *Interview:* "Docker gives **reproducible environments**. The same image runs in dev, CI and production."

---

## 2. The `Dockerfile`, line by line

```dockerfile
FROM python:3.12-slim                       # 1. small Linux with Python already inside
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 HF_HOME=/app/.cache/huggingface
RUN apt-get install ... libgl1 libglib2.0-0 libgomp1   # 3. small Linux libs for OCR + torch
WORKDIR /app
RUN pip install torch==2.16.0 --index-url https://download.pytorch.org/whl/cpu   # 4. CPU torch
COPY requirements.txt .
RUN pip install -r requirements.txt         # 5. all other packages
COPY . .                                    # 6. our code
RUN useradd -m -u 1000 user ... ; USER user #    run as a normal user (safer)
RUN python -c "...SentenceTransformer(...); CrossEncoder(...)"   # 7. pre-download models
EXPOSE 7860 8000
CMD ["sh", "scripts/start.sh"]              # 8. what runs when the box starts
```

Three smart tricks worth explaining in an interview:

1. **CPU-only torch first.** Normal `pip install torch` on Linux downloads ~2 GB of GPU code.
   Free servers have no GPU, so we install the ~200 MB CPU build. Smaller image, faster deploy.
2. **Copy `requirements.txt` before the code (layer caching).** Docker remembers each step.
   If only your code changes, it **reuses** the slow "pip install" step. Rebuilds take seconds, not minutes.
3. **Bake the models in.** The embedding model and reranker are downloaded **while building**,
   so the app doesn't download ~100 MB every time it starts.

`.dockerignore` keeps `.env` (your keys!), `.venv`, `storage/` and `.git` **out of the image**.
🔐 Secrets are given to the container at **run time**, never baked into the image.

---

## 3. `scripts/start.sh` — one box, two programs

```sh
uvicorn app.api.main:app --host 0.0.0.0 --port 8000 &          # API in the background
if [ "$LOAD_SAMPLES" = "true" ]; then (... load_samples ...) & fi  # demo data, optional
exec streamlit run ui/app.py --server.port "${PORT:-7860}" ...  # the web UI
```
- `&` = "run in the background and continue".
- `0.0.0.0` = "accept connections from outside the container" (`localhost` would only accept from inside).
- `${PORT:-7860}` = use `$PORT` if the cloud gives one, else 7860.
- The UI calls the API at `http://localhost:8000`, which works because both run **in the same box**.

> 💡 In a bigger company you'd run the API and UI as **two separate containers** (so you can scale
> them separately). One box is simpler and fits the free tier.

`.gitattributes` says `*.sh text eol=lf`. Windows uses different line endings (CRLF). Linux's `sh`
breaks on those, so Git always keeps `start.sh` with Linux endings.

---

## 4. `docker-compose.yml` — the full system with one command

```yaml
services:
  db:      postgres:16, user/password documind, healthcheck "pg_isready", volume pgdata
  app:     build: .   env_file: .env   DATABASE_URL=...@db:5432/documind   LOAD_SAMPLES=true
           ports 7860 (UI) + 8000 (API)   volume storage   depends_on db (healthy)
```
- **`db`** = a real **PostgreSQL** server from the official image. Nothing to install on your computer except Docker Desktop.
- Inside compose, containers find each other **by service name**: the app connects to host **`db`**.
- **healthcheck + `depends_on: condition: service_healthy`** = the app waits until Postgres is ready.
- **Volumes** `pgdata` and `storage` keep your data when you stop the containers.
- `env_file: .env` passes your API keys to the app at run time.

### ▶️ Run it
```bash
docker compose up --build        # first time: builds the image (~5-10 min), then starts everything
```
Wait for `You can now view your Streamlit app`, then open:
- **http://localhost:7860** → DocuMind web UI (login `admin` / `documind123`)
- **http://localhost:8000/docs** → the API's interactive docs

The 9 sample documents load by themselves in the background (≈1 minute, uses your free LLM quota).

```bash
docker compose down              # stop (data is kept in volumes)
docker compose down -v           # stop AND delete the data (fresh start)
docker compose up -d db          # start ONLY PostgreSQL (to use it from your local Python)
docker compose logs -f app       # watch the app's logs
```

### Local Python + Postgres in Docker (optional)
1. `docker compose up -d db`
2. In `.env`, remove the `#` in front of `DATABASE_URL=postgresql+psycopg://...@localhost:5433/documind`
   (port **5433** on your laptop → 5432 inside the container, so it never clashes with another Postgres)
3. `python -m scripts.check_setup` → should say **PostgreSQL database works**.
4. `python -m scripts.load_samples --approve`

Same code, different database: that's the power of **SQLAlchemy** (see `10_backend.md`).

---

## 5. CI with GitHub Actions 🤖

**What it is:** a robot on GitHub that runs your checks on **every push**.
**Analogy:** a quality inspector at the end of a factory line. Bad product → red light, it stops.

`.github/workflows/ci.yml` does, on a fresh Linux machine:
1. Checks out the code, installs Python 3.12 (with pip cache).
2. Installs CPU torch, then `requirements-dev.txt`.
3. `ruff check .` → code style and obvious mistakes.
4. `pytest -v` → our tests. **No API keys needed**: tests use a temporary SQLite DB, and the
   tests that call real LLMs are marked `llm` and skipped (see `11_evaluation_safety.md`).

### See it
GitHub repo → **Actions** tab → click the latest **CI** run. ✅ green = all good. ❌ red → click the
failed step to read the error. The green tick also appears next to each commit.

🎤 *Interview:* "CI catches broken code **before** it reaches users. I kept LLM tests out of CI
because they are slow, cost quota and are non-deterministic; CI runs fast deterministic tests."

**CD** (Continuous **Deployment**) = after CI passes, deploy automatically. We made deploy a
**manual button** instead, so you never burn free quota by accident.

---

## 6. Free live demo on Hugging Face Spaces 🌍 (optional)

**Hugging Face Spaces** gives a free server (2 CPU, 16 GB RAM) that runs our **Docker** image and
gives a public URL like `https://huggingface.co/spaces/<you>/documind`. No credit card.

Things to know about the free tier:
- The Space **sleeps** after ~48 hours without visitors; the first visit wakes it (takes a minute).
- Its disk is **temporary**: on restart, data is wiped. That's why `LOAD_SAMPLES=true` reloads the samples.
- It uses **your** Groq/Gemini keys (as Space secrets). Visitors use your free quota.
  ⚠️ Change `DEMO_PASSWORD` and `JWT_SECRET` before making it public.

### Click-by-click
**A. Create the Space**
1. Go to **huggingface.co** → log in → top-right profile picture → **New Space**.
2. **Space name:** `documind`. **License:** MIT. **SDK:** select **Docker** → template **Blank**.
3. **Hardware:** *CPU basic · Free*. **Visibility:** Public. Click **Create Space**.

**B. Add the secrets to the Space** (they become environment variables in the container)
1. In the Space → **Settings** → scroll to **Variables and secrets** → **New secret**.
2. Add one by one: `GROQ_API_KEY`, `GOOGLE_API_KEY`, `JWT_SECRET` (any long random text),
   `DEMO_PASSWORD` (your own password). Optional: `LANGSMITH_API_KEY`, `LANGSMITH_TRACING`=`true`,
   `LANGSMITH_ENDPOINT` (same value as your `.env`).
3. **New variable** (not secret): `LOAD_SAMPLES` = `true`.

**C. Create a WRITE token on Hugging Face**
1. Profile picture → **Settings** → **Access Tokens** → **Create new token**.
2. Token type: **Write**. Name: `github-deploy`. **Create** → copy it (shown only once).

**D. Give GitHub the token and the Space name**
1. GitHub repo → **Settings** → **Secrets and variables** → **Actions**.
2. Tab **Secrets** → **New repository secret** → Name `HF_WRITE_TOKEN`, paste the token → **Add secret**.
3. Tab **Variables** → **New repository variable** → Name `HF_SPACE`, value `your-hf-username/documind`.

**E. Deploy**
1. GitHub repo → **Actions** → left list **Deploy to Hugging Face Space** → **Run workflow** → **Run workflow**.
2. When it's green, open your Space. It shows **Building** (~10 min the first time), then **Running**.
3. Your live URL is the Space page. Put it on your resume and GitHub README! 🎉

The workflow uploads the app files (not `learning/`, `tests/`, `.github/`, `CLAUDE.md`) and adds the small settings
block that Spaces needs at the top of `README.md` (`sdk: docker`, `app_port: 7860`).

**Alternative:** Render.com also has a free tier for Docker web services (it sleeps after 15 minutes
idle and has less RAM, so the ML models may not fit). Spaces is the better free fit here.

---

## 7. Big cloud platforms (theory only — they need a credit card)

| Need | AWS | Azure | Google Cloud |
|---|---|---|---|
| Run a container | ECS / App Runner | Container Apps | Cloud Run |
| Managed LLMs | Bedrock | Azure OpenAI | Vertex AI |
| PostgreSQL | RDS | Azure Database for PostgreSQL | Cloud SQL |
| Store files | S3 | Blob Storage | Cloud Storage |
| Secrets | Secrets Manager | Key Vault | Secret Manager |

A production version of DocuMind would be: **container image → registry → Cloud Run/ECS**, a managed
**Postgres**, files in **S3**, secrets in a **secret manager**, and **autoscaling**. The code would not
change, only the settings (`DATABASE_URL`, keys). That's why we kept all settings in `.env` + `app/config.py`.

---

## ✍️ Try it yourself

1. Run `docker compose up --build`, open http://localhost:7860, ask *"How much do we owe in total?"*.
2. Run `docker compose down` then `docker compose up` again. Are the documents still there? (Volumes!)
   Now try `docker compose down -v` + `up`. What changed?
3. Change one line of `ui/app.py` (e.g. the title) and rebuild. Notice the **pip install** step is `CACHED`.
4. Make a small style mistake (an unused `import os` in any file), push to a branch, and watch CI go ❌.
5. Run `docker images` and find the size of the DocuMind image. Why is CPU torch important?

---

## 🎤 Interview questions (with simple answers)

1. **What is Docker and why use it?** → It packs the app with all its dependencies into an image that runs the same everywhere. No "works on my machine" problems.
2. **Image vs container?** → Image = the packed recipe result (read-only). Container = a running copy of it.
3. **How do you keep Docker images small and builds fast?** → Slim base image, CPU-only torch, no pip cache, `.dockerignore`, and copying `requirements.txt` before the code so the install layer is cached.
4. **How do you handle secrets in Docker?** → Never in the image. Pass them at run time (env vars, `env_file`, or the cloud's secret manager). `.env` is in `.gitignore` and `.dockerignore`.
5. **What does docker compose do?** → Starts several containers together (our app + PostgreSQL) with networking, volumes and start order.
6. **How does the app container find the database?** → Compose creates a network where each service's name is its hostname, so the URL uses `db:5432`.
7. **What is CI/CD?** → CI = automatically test every change (we run ruff + pytest on GitHub Actions). CD = automatically deploy after tests pass.
8. **Why aren't LLM tests in CI?** → They are slow, need API keys, use quota and give slightly different answers each time. CI runs deterministic tests; LLM quality is checked separately with evaluations.
9. **How would you deploy this on AWS?** → Push the image to ECR, run it on ECS/App Runner, use RDS for Postgres, S3 for files, Secrets Manager for keys, and Bedrock if we wanted a managed LLM.
10. **How would you scale it for many users?** → Run API and UI as separate containers, run several API copies behind a load balancer, move the vector store to a server (Chroma server/managed vector DB), use Postgres for checkpoints, and queue slow ingestion jobs.
