# Legal and Loan Advisory

Frontend is built with `HTML + CSS + JavaScript`.
Backend is built with `Python + SQLite (SQL)`.

## 3 Backend Modules

1. `backend/modules/legal_module.py`
   - checks whether document is `Real` or `Fake`
2. `backend/modules/loan_module.py`
   - checks loan `Eligible` / `Conditional` / `Not Eligible`
3. `backend/modules/final_module.py`
   - combines legal + loan outputs and returns final `Safe` / `Risk` / `Avoid`

## SQL Storage

- `backend/database.py` creates and uses SQLite database:
  - `backend/advisory.db`
- Every evaluation is stored in SQL table `evaluations`.

## Run

```bash
pip install flask
python web_app.py
```

Open: `http://127.0.0.1:5000`

## Frontend Files

- `templates/index.html`
- `static/style.css`
- `static/app.js`
