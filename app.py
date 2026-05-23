from datetime import datetime
import json
import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

app = FastAPI(
    title="Greenfield Primary — Attendance Demo Backend",
    description="Mock Wonde/Arbor integration for Retell AI testing.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────────────────────────────
#  PERSISTENCE — saved next to app.py
# ─────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ABSENCE_FILE = os.path.join(BASE_DIR, "absences.json")
DASHBOARD_FILE = os.path.join(BASE_DIR, "static", "dashboard.html")


def load_absences() -> list[dict]:
    if os.path.exists(ABSENCE_FILE):
        with open(ABSENCE_FILE, "r") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return []
    return []


def save_absences(log: list[dict]):
    with open(ABSENCE_FILE, "w") as f:
        json.dump(log, f, indent=2)


# Load existing records on startup
absence_log: list[dict] = load_absences()

# ─────────────────────────────────────────────
#  MOCK STUDENT DATABASE
# ─────────────────────────────────────────────
STUDENTS = [
    {"id": "S001", "first_name": "Aisha", "last_name": "Rahman", "class": "Blue 1", "year_group": "Year 3"},
    {"id": "S002", "first_name": "Oliver", "last_name": "Smith", "class": "Blue 2", "year_group": "Year 3"},
    {"id": "S003", "first_name": "Fatima", "last_name": "Hassan", "class": "Green 1", "year_group": "Year 4"},
    {"id": "S004", "first_name": "Liam", "last_name": "Johnson", "class": "Green 2", "year_group": "Year 4"},
    {"id": "S005", "first_name": "Zara", "last_name": "Ali", "class": "Orange 1", "year_group": "Year 5"},
    {"id": "S006", "first_name": "Noah", "last_name": "Williams", "class": "Orange 2", "year_group": "Year 5"},
    {"id": "S007", "first_name": "Amara", "last_name": "Patel", "class": "Blue 3", "year_group": "Year 3"},
    {"id": "S008", "first_name": "George", "last_name": "Brown", "class": "Green 3", "year_group": "Year 4"},
    {"id": "S009", "first_name": "Mariam", "last_name": "Khan", "class": "Blue 6", "year_group": "Year 3"},
    {"id": "S010", "first_name": "Ethan", "last_name": "Davis", "class": "Orange 3", "year_group": "Year 5"},
]

ABSENCE_CODE_MAP = {
    "illness": {"code": "I", "label": "Illness"},
    "medical": {"code": "M", "label": "Medical/dental appointment"},
    "family_emergency": {"code": "C", "label": "Authorised absence — family emergency"},
    "bereavement": {"code": "C", "label": "Authorised absence — bereavement"},
    "religious": {"code": "R", "label": "Religious observance"},
    "holiday": {"code": "H", "label": "Holiday"},
    "other": {"code": "N", "label": "No reason provided yet"},
}


# ─────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────
def find_student(name: str):
    name_lower = name.strip().lower()
    for s in STUDENTS:
        if s["last_name"].lower() == name_lower:
            return s
    for s in STUDENTS:
        full = f"{s['first_name']} {s['last_name']}".lower()
        if name_lower in full or s["first_name"].lower() == name_lower:
            return s
    return None


def find_student_by_id(student_id: str):
    for s in STUDENTS:
        if s["id"] == student_id:
            return s
    return None


def resolve_class(student_id: str, student_name: str, class_hint: str = "") -> str:
    student = find_student_by_id(student_id) if student_id and student_id != "UNKNOWN" else None
    if not student and student_name:
        student = find_student(student_name)
    if student:
        return student["class"]
    return class_hint or "—"


def retell_args(body: dict) -> dict:
    return body.get("args", body) if body else {}


async def get_json_body(request: Request) -> dict:
    try:
        body = await request.json()
        return body if isinstance(body, dict) else {}
    except Exception:
        return {}


# ─────────────────────────────────────────────
#  ROUTES
# ─────────────────────────────────────────────
@app.get("/dashboard")
def dashboard():
    return FileResponse(DASHBOARD_FILE)


@app.get("/")
def health():
    return {
        "status": "ok",
        "service": "Greenfield Primary — Attendance Demo Backend",
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "students_loaded": len(STUDENTS),
        "absences_logged": len(absence_log),
        "persistence_file": ABSENCE_FILE,
    }


@app.post("/extract_student_info")
async def extract_student_info(request: Request):
    args = retell_args(await get_json_body(request))
    student_name = args.get("student_name", "")
    class_hint = args.get("class_or_year", "")

    if not student_name:
        return {
            "success": False,
            "message": "I didn't catch the child's name. Could you repeat it for me?",
        }

    student = find_student(student_name)

    if student:
        print(f"\n[STUDENT FOUND] {student['first_name']} {student['last_name']} — {student['class']}\n")
        return {
            "success": True,
            "student_id": student["id"],
            "full_name": f"{student['first_name']} {student['last_name']}",
            "class": student["class"],
            "year_group": student["year_group"],
            "message": f"Found {student['first_name']} {student['last_name']} in {student['class']}.",
        }

    print(f"\n[STUDENT NOT FOUND] '{student_name}' — logging as-given\n")
    return {
        "success": False,
        "student_id": None,
        "full_name": student_name,
        "class": class_hint or "Unknown",
        "year_group": "Unknown",
        "message": (
            f"I couldn't find a match for {student_name}. "
            "I'll record the name as given and the school will follow up."
        ),
    }


@app.post("/record_absence")
async def record_absence(request: Request):
    args = retell_args(await get_json_body(request))

    student_id = args.get("student_id", "UNKNOWN")
    student_name = args.get("student_name", "Unknown")
    class_hint = args.get("class", args.get("class_or_year", ""))
    session = args.get("session", "ALL_DAY").upper()
    absence_reason = args.get("absence_reason", "other").lower()
    reason_text = args.get("reason_text", "No detail provided")
    date = args.get("date", datetime.now().strftime("%Y-%m-%d"))

    session_label = {
        "AM": "Morning only",
        "PM": "Afternoon only",
        "ALL_DAY": "Full day",
        "FULL_DAY": "Full day",
    }.get(session, "Full day")

    code_info = ABSENCE_CODE_MAP.get(absence_reason, ABSENCE_CODE_MAP["other"])

    record = {
        "id": len(absence_log) + 1,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "date": date,
        "student_id": student_id,
        "student_name": student_name,
        "class": resolve_class(student_id, student_name, class_hint),
        "session": session_label,
        "absence_code": code_info["code"],
        "absence_label": code_info["label"],
        "reason_text": reason_text,
        "logged_by": "AI Receptionist — Aria",
        "status": "pending_review",
    }

    absence_log.append(record)
    save_absences(absence_log)

    print(f"\n[ABSENCE LOGGED] {json.dumps(record, indent=2)}\n")

    return {
        "success": True,
        "record_id": record["id"],
        "message": (
            f"Absence recorded for {student_name} — {session_label}. "
            f"DfE code: {code_info['code']} ({code_info['label']})."
        ),
    }


@app.post("/end_call")
def end_call():
    return {"success": True, "message": "Call ended."}


@app.post("/transfer_to_office")
async def transfer_to_office(request: Request):
    body = await get_json_body(request)
    print(f"\n[SAFEGUARDING FLAG] Transfer requested — {body}\n")
    return {"success": True, "message": "Transferring to school office."}


@app.get("/absences")
def get_absences():
    return {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "total": len(absence_log),
        "absences": absence_log,
    }


@app.get("/students")
def get_students():
    return {"total": len(STUDENTS), "students": STUDENTS}


@app.post("/reset")
def reset():
    absence_log.clear()
    save_absences(absence_log)
    return {"success": True, "message": "Absence log cleared and file reset."}
