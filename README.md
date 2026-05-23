# Attendance Backend — Setup & Run Guide

## What this is

A lightweight mock backend (FastAPI) that simulates what your real Wonde/Arbor integration will eventually do. Retell AI can call these endpoints during a voice call; for now, run and test locally only.

---

## 1. Install dependencies

```bash
pip install -r requirements.txt
```

---

## 2. Run the server

```bash
uvicorn app:app --reload --port 5000
```

- API: http://localhost:8000 (or `--port 5000` if that port is free)
- **Dashboard:** http://localhost:8000/dashboard
- Interactive docs: http://localhost:8000/docs
- Health JSON: http://localhost:8000/

Absences are persisted to `absences.json` next to `app.py` (survives server restarts). `POST /reset` clears memory and the file.

---

## 3. Test endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/` | Health check |
| GET | `/students` | Mock student list |
| GET | `/absences` | Logged absences this session |
| POST | `/extract_student_info` | Student lookup |
| POST | `/record_absence` | Log an absence |
| POST | `/end_call` | End call signal |
| POST | `/transfer_to_office` | Safeguarding flag |
| POST | `/reset` | Clear absence log |

### Example: extract student

```bash
curl -X POST http://localhost:5000/extract_student_info ^
  -H "Content-Type: application/json" ^
  -d "{\"args\": {\"student_name\": \"Rahman\"}}"
```

### Example: record absence

```bash
curl -X POST http://localhost:5000/record_absence ^
  -H "Content-Type: application/json" ^
  -d "{\"args\": {\"student_id\": \"S001\", \"student_name\": \"Aisha Rahman\", \"session\": \"ALL_DAY\", \"absence_reason\": \"illness\", \"reason_text\": \"Fever\"}}"
```

Use `/docs` to try all endpoints in the browser.

---

## Retell AI tools (when you expose publicly later)

Same paths as above; base URL will be your public host. Retell sends POST bodies with parameters under `args` (the API accepts flat JSON too).

---

## Mock students

| Name | Class | Year |
|------|-------|------|
| Aisha Rahman | Blue 1 | Year 3 |
| Oliver Smith | Blue 2 | Year 3 |
| Fatima Hassan | Green 1 | Year 4 |
| Liam Johnson | Green 2 | Year 4 |
| Zara Ali | Orange 1 | Year 5 |
| Noah Williams | Orange 2 | Year 5 |
| Amara Patel | Blue 3 | Year 3 |
| George Brown | Green 3 | Year 4 |
| Mariam Khan | Blue 6 | Year 3 |
| Ethan Davis | Orange 3 | Year 5 |

---

## Absence reason → DfE code

| Reason key | Code | Label |
|------------|------|-------|
| illness | I | Illness |
| medical | M | Medical/dental appointment |
| family_emergency | C | Authorised absence — family emergency |
| bereavement | C | Authorised absence — bereavement |
| religious | R | Religious observance |
| holiday | H | Holiday |
| other | N | No reason provided yet |
