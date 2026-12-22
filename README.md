# ThinkBridge

ThinkBridge helps a mentor teach a student how to reason without opening a direct messaging channel. The mentor sets a problem and a rubric. The student works independently and can request approved prompts. Cohere suggests an evaluation. The mentor decides the marks and approves what the student sees.

## Getting started

1. Install [uv](https://docs.astral.sh/uv/). The project uses Python 3.13.
2. Install locked dependencies:

```powershell
uv sync --locked
```

3. Create a local `.env` file from the template and add your Cohere API key (leave it empty to run in manual fallback mode). Keep `.env` private and out of version control.

```powershell
Copy-Item .env.example .env
```

4. Apply database migrations, create a superuser, and start the development server:

```powershell
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

5. Open `http://127.0.0.1:8000/` to sign in. Press `Ctrl+C` to stop the server. SQLite persists data in `db.sqlite3` between runs.
6. Sign in at `http://127.0.0.1:8000/admin/` and add a user with role **Mentor** (leave staff and superuser off for mentors). Public registration creates students only.
7. Register a student in a separate browser profile. On login, the least-loaded active mentor is assigned automatically (if none exists yet, create one and sign the student in again). Existing mentor assignments are preserved.

| Environment variable | Purpose |
| --- | --- |
| COHERE_API_KEY | Server-side credential for live AI operations. Empty enables the manual path. |
| COHERE_MODEL | Defaults to command-a-03-2025. Use a model with Chat V2 JSON output. |
| DJANGO_SECRET_KEY | Optional local override. Otherwise a development key is generated in the ignored .django-key file. |
| DJANGO_DEBUG | Defaults to 1 for local development. |

Python includes SQLite. Django opens the database directly, so there is no database service to start. Keep the database file private.

## Coaching cycle

1. Answer five scenarios without hints. The diagnostic combines constraints, evidence, alternatives and a testable conclusion. Each contributes 0–25 points per skill. The analysis is educational and indicative.
2. As mentor, open the learner’s profile, inspect the diagnostic and create a text assignment. Review the three progressive hints and edit or regenerate before publishing. With hints off the assignment publishes immediately.
3. As student, save a draft or submit without help. Before hint one, write at least 40 characters with six distinct words. The application saves that attempt and reveals one prompt per click.
4. As mentor, compare the attempts, review the advisory evaluation, choose marks, enter improvement areas and preview feedback. Approve to release the score and feedback. Private notes remain private.
5. For independent work, use a different scenario with the same target skill, difficulty and evaluation criteria. Independent tasks disable hints automatically.

If AI is unavailable, the diagnostic stays saved and can be retried. A mentor can supply hints manually or publish without them, retry an evaluation, or choose a prewritten skill exercise and complete the review. The dashboard uses saved results only.

## Architecture and data

Django views handle requests. Django forms validate input. The ORM reads and writes SQLite. Django templates render HTML with local Bootstrap 5 CSS, custom CSS, vanilla JavaScript and Chart.js. Python-dotenv loads configuration. The Cohere Python SDK runs on the Django server. There is no agent framework, task queue or frontend build step.

| Location | What lives there |
| --- | --- |
| config | URL routes, settings and the shared Cohere adapter |
| accounts | Custom user, registration, authorization, admin and login allocation |
| assessments | Diagnostic questions, stored responses, result and five skill names |
| coaching | Assignment forms, workflow, review, access queries and dashboard calculations |
| templates and static | Pages, reusable fragments, styles, form behavior and charts |
| db.sqlite3 | Local SQLite database, excluded from Git |

A user may have one mentor. Each mentor can have many students. A student has at most one diagnostic. Each assignment links one author and one student. Its single row stores approved hints, the first assisted attempt, current or final answer, evaluation and release state. One field per final answer makes a second submission unnecessary. Revision checks reject stale updates. Generated migrations describe table changes.

**Progress.** Completion equals completed tasks divided by all published tasks including completed ones. Drafts are excluded. Each approved mark is converted to a percentage before averaging. Practice includes every non-independent task. The assisted figure includes only work with at least one hint. Independent work has its own series. A dash represents missing evidence.

## Verification

```powershell
uv run python manage.py check
uv run python manage.py makemigrations --check
uv run python manage.py test
```

Tests use a temporary SQLite database and mocked AI responses. They leave your local records and API credits untouched.

## Assumptions and limitations

- This is a local MVP. Synchronous AI calls can take several seconds. Manual retries may consume credits. Text entered for AI operations goes to Cohere. Avoid sensitive personal information.
- A mentor must review generated hints for solution leakage and feedback for accuracy. Prompt separation and field validation reduce risks but cannot guarantee correct reasoning or prevent every misuse of free text.
- The first independent task for a skill can stand alone. Later comparisons with practice use matching difficulty and normalized criteria. A mentor must judge whether the new scenario is genuinely comparable. The app detects repeated wording, not paraphrases.
- Assignments require a stable mentor relationship. Reassigning a student can leave earlier work inaccessible for review. Complete open reviews before changing mentors.
- No messaging, file uploads, multiple-choice questions or resubmission after final submission. The app does not assess intelligence.

Future improvements include audited mentor handovers, rubric calibration on reviewed examples, accessibility testing with learners and background execution if AI latency becomes a bottleneck. Before public deployment, replace the development server, configure HTTPS, secure cookies, static file hosting, backups and appropriate data retention.
