# Mathlytic

Mathlytic is a web platform for practising single-variable differentiation step by step. A student writes one
line of working at a time, and Mathlytic checks each line with symbolic maths, names the likely mistake with a
trained classifier, shows the graph of the function and its derivative, and tracks progress over time.

## Features

- Sign up, log in, log out, account settings, research-consent setting, account deletion and password reset by email; sessions end after 30 minutes of inactivity
- Practice problems by topic, or any question the student types in
- Step-by-step checking with SymPy: correct, incorrect, incomplete or uncertain
- Mistake naming for the basic rules with a trained Linear SVM step classifier
- First-mistake detection that links each step to the steps it builds on; repeated or unclear wrong steps are not counted as new mistakes
- Worked examples from a bank of 30, chosen to match the rules the question needs
- Interactive Plotly.js graph of f(x) and f'(x) after the question is finished, with zoom, pan, hover values and PNG download
- Solution history with search, topic, outcome and date filters, 20 attempts per page, a step timeline for each attempt and Plotly.js progress charts on the dashboard
- Unfinished attempts can be continued later from the dashboard, the history or the attempt page; any problem can be retried
- Optional email to a teacher with the steps, feedback and graph, sent through Gmail, logged, and limited to 10 per student per day

## Tech stack

| Part | Tools |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy, Alembic, PostgreSQL, PyJWT, bcrypt |
| Maths and ML | SymPy, NumPy, scikit-learn, pandas, Pillow |
| Frontend | React, Vite, React Router, KaTeX, Plotly.js |

## Quick start on Windows

1. Put your `backend\.env` file in place (or let `setup.bat` create one from `.env.example` and fill it in).
2. Double-click `setup.bat` once. It installs everything and updates the database.
3. Double-click `start.bat` whenever you want to run Mathlytic. It opens http://localhost:5173.

## Run it on Windows step by step

You need Python 3.13, Node.js 22 or newer, and PostgreSQL with a database called `mathlytic`.

**Backend** (first terminal)

```
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Open `backend\.env` and fill in `DATABASE_URL` and a long random `JWT_SECRET`. Then:

```
alembic upgrade head
uvicorn app.main:app --reload
```

The API runs at http://localhost:8000 and its documentation at http://localhost:8000/docs.

**Frontend** (second terminal)

```
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

## Sending real email through Gmail

1. Turn on 2-Step Verification for the Gmail account.
2. Create an App Password at https://myaccount.google.com/apppasswords.
3. In `backend\.env`, set `SMTP_USER` to the Gmail address and `SMTP_PASSWORD` to the 16-letter App Password.
4. Check it works:

```
python -m app.send_test_email your.address@gmail.com
```

With `SMTP_HOST` left empty, emails are printed in the backend terminal instead of being sent.

## Tests and model

```
cd backend
pytest -q
python -m ml.generate_dataset
python -m ml.train
python -m ml.evaluate_benchmark
```

`ml/reports/evaluation.md` holds the model evaluation, and `ml/reports/benchmark.md` the benchmark results.
`docs/` holds the error taxonomy and the ER, use-case and activity diagrams.

## Project layout

```
backend/
  app/           API, maths engine, classifier, email
  alembic/       database migrations
  ml/            dataset generator, training, benchmark, reports
  tests/         pytest suite
frontend/
  src/pages/     one file per screen
  src/components/ charts, graph, logo and shared pieces
docs/            taxonomy guide and diagrams
```
