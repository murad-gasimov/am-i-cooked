# Am I Cooked?

![CI](https://github.com/murad-gasimov/am-i-cooked/actions/workflows/ci.yml/badge.svg)

**Am I Cooked?** is a Flask web app and JSON API for UE606 Software Engineering. Students enter their current grade and remaining final weight across French (0-20), Percentage (0-100%), and GPA (0.0-4.0) scales to get an instant pass or rattrapage verdict plus the exact final exam score needed. It implements the full PW#1-PW#8 pipeline: Git, Flask routes, Pytest, GitHub Actions CI, Docker, GHCR CD, Render auto-deploy, and UptimeRobot monitoring with rollback.

## Team members

- Murad Gasimov (`@murad-gasimov`)
- Yusif Rashidli (`@4311kamil`)

## Live app & video

- **Live URL (Render):** https://am-i-cooked-kh5i.onrender.com
- **Presentation video:** https://drive.google.com/file/d/1lpSOmvEfEl5jTF-jexlOltSF1SVKlJ2K/view?usp=sharing

### Video timestamps

| # | Segment | Timestamp |
| - | ------- | --------- |
| 0 | Introduction and pipeline diagram | `00:00` |
| 1 | Repository tour (PW#1, PW#2) | `01:17` |
| 2 | App and container (PW#2, PW#5) | `02:48` |
| 3 | Tests (PW#3) | `04:27` |
| 4 | Design patterns (Bonus) | `05:18` |
| 5 | Commit to production - uncut (PW#4, PW#6, PW#7) | `06:31` |
| 6 | Failure and recovery - uncut (PW#8) | `08:51` |
| 7 | Wrap-up | `12:23` |

## Pipeline overview

```mermaid
flowchart LR
    A[Branch & Commit] --> B[Pull Request]
    B --> C[GitHub Actions CI: pytest]
    C -->|Pass| D[Merge to main]
    D --> E[CD: Docker -> GHCR]
    D --> F[Render Auto-Deploy]
    F --> G[Logs + UptimeRobot]
    G -->|Incident| H[Render Rollback]
```

1. **Branch & PR (PW#1):** Feature branches merged via Pull Requests into `main`.
2. **CI (PW#4):** `.github/workflows/ci.yml` runs `pytest -v` on PRs.
3. **CD (PW#6):** `.github/workflows/cd.yml` pushes `:latest` and `:<sha>` to GHCR on merge.
4. **Deploy (PW#7):** Render auto-deploys from `main` using `Dockerfile`.
5. **Monitor & rollback (PW#8):** Render logs, UptimeRobot on `/health`, rollback via Events.

## Design patterns

- **Singleton** (`src/store.py`, `CourseStore`): One shared in-memory store via `__new__` / `get_instance()`.
- **Strategy** (`src/calculators.py`, `GradingStrategy` subclasses): Encapsulates French, Percentage, and GPA thresholds without route branching.
- **Factory Method** (`src/calculators.py`, `GradingCreator` subclasses): Decouples Flask routes from concrete strategy instantiation.

## Run locally (without Docker)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -v
python -m src.app
```

Open `http://localhost:5000`.

## Run locally (with Docker)

```bash
docker build -t am-i-cooked .
docker run --rm -p 5000:5000 am-i-cooked
```

Open `http://localhost:5000` (health check: `/health`).

## Routes

- `GET /` - Main UI
- `GET /health` - Health check JSON
- `GET /courses` | `POST /courses` - List or save courses
- `POST /api/evaluate` - Stateless evaluation JSON
- `GET /courses/<id>` | `GET /courses/<id>/view` - Single course JSON / HTML
- `GET /verdict/<system>/<score>` - Instant verdict (`?remaining_weight=50`, `?format=json`)

## Contribution table

| Member | Responsibilities |
| ------ | ---------------- |
| Murad Gasimov (`@murad-gasimov`) | Flask core app, design patterns (Bonus), Dockerfile, GitHub Actions CI/CD, calculator unit tests & Render auto-deploy |
| Yusif Rashidli (`@4311kamil`) | Route/API integration tests, feature branch & PR workflow, UptimeRobot monitoring, logs & rollback demo (PW#8), README updates & video presentation |
