#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
University CLI (single-file version)
- Classes: Student, Subject, Database
- Data file: students.data (JSON)
- Colour, indentation, and prompts exactly as specified
"""

import json
import os
import random
import re
from typing import List, Dict, Optional

# ----------------------------- Colours & formatting -----------------------------

RESET = "\033[0m"
# "Sky blue" ≈ bright cyan
C_SKY   = "\033[96m"
C_YELLOW= "\033[93m"
C_RED   = "\033[91m"
C_GREEN = "\033[92m"

def colour(text: str, c: str) -> str:
    return f"{c}{text}{RESET}"

def indent_str(depth: int) -> str:
    return "  " * depth  # two spaces per level

def say(depth: int, text: str, c: Optional[str] = None) -> None:
    """Print a line with indentation and optional colour."""
    if c:
        print(indent_str(depth) + colour(text, c))
    else:
        print(indent_str(depth) + text)

def ask(depth: int, prompt_text: str, c: Optional[str] = None) -> str:
    """Prompt on the same line, with indentation and optional colour."""
    prompt = indent_str(depth) + (colour(prompt_text, c) if c else prompt_text)
    return input(prompt).strip()

# ----------------------------- Validation rules -----------------------------

EMAIL_RE    = re.compile(r"^[A-Za-z]+[.][A-Za-z]+@university\.com$")
PASSWORD_RE = re.compile(r"^[A-Z][A-Za-z]{4,}\d{3,}$")

def valid_email(email: str) -> bool:
    return EMAIL_RE.match(email) is not None

def valid_password(pw: str) -> bool:
    return PASSWORD_RE.match(pw) is not None

def email_to_name(email: str) -> str:
    # john.smith@university.com -> John Smith
    local = email.split("@")[0]
    if "." in local:
        first, last = local.split(".", 1)
        return f"{first.capitalize()} {last.capitalize()}"
    return local.capitalize()

# ----------------------------- Domain classes -----------------------------

def grade_from_mark(mark: int) -> str:
    if mark < 50:    return "Z"
    if mark < 65:    return "P"
    if mark < 75:    return "C"
    if mark < 85:    return "D"
    return "HD"

class Subject:
    def __init__(self, sid: str, mark: int, grade: str):
        self.id = sid       # 3-digit string
        self.mark = mark    # int 25-100
        self.grade = grade  # Z/P/C/D/HD

    def to_dict(self) -> Dict:
        return {"id": self.id, "mark": self.mark, "grade": self.grade}

    @staticmethod
    def from_dict(d: Dict) -> "Subject":
        return Subject(d["id"], int(d["mark"]), d["grade"])

class Student:
    def __init__(self, sid: str, name: str, email: str, password: str, subjects: Optional[List[Subject]] = None):
        self.id = sid            # 6-digit string
        self.name = name
        self.email = email
        self.password = password
        self.subjects: List[Subject] = subjects or []

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "password": self.password,
            "subjects": [s.to_dict() for s in self.subjects],
        }

    @staticmethod
    def from_dict(d: Dict) -> "Student":
        subs = [Subject.from_dict(s) for s in d.get("subjects", [])]
        return Student(d["id"], d["name"], d["email"], d["password"], subs)

    # Business rules
    def can_enrol_more(self) -> bool:
        return len(self.subjects) < 4

    def has_subject_id(self, sid: str) -> bool:
        return any(s.id == sid for s in self.subjects)

    def add_subject(self, s: Subject) -> None:
        if self.can_enrol_more():
            self.subjects.append(s)

    def remove_subject(self, sid: str) -> bool:
        for i, s in enumerate(self.subjects):
            if s.id == sid:
                del self.subjects[i]
                return True
        return False

    def average_mark(self) -> Optional[float]:
        if not self.subjects:
            return None
        return sum(s.mark for s in self.subjects) / len(self.subjects)

    def grade_from_average(self) -> Optional[str]:
        avg = self.average_mark()
        if avg is None:
            return None
        return grade_from_mark(int(round(avg)))

# ----------------------------- Persistence layer -----------------------------

DATA_FILE = "students.data"

class Database:
    @staticmethod
    def ensure_file() -> None:
        if not os.path.exists(DATA_FILE):
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump([], f)

    @staticmethod
    def load_students() -> List[Student]:
        Database.ensure_file()
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            try:
                raw = json.load(f)
            except json.JSONDecodeError:
                raw = []
        return [Student.from_dict(r) for r in raw]

    @staticmethod
    def save_students(students: List[Student]) -> None:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump([s.to_dict() for s in students], f, indent=2)

    @staticmethod
    def clear() -> None:
        Database.save_students([])

# ----------------------------- Utility generators -----------------------------

def gen_student_id(existing_ids: List[str]) -> str:
    # Unique 6-digit, 000001..999999
    while True:
        sid = f"{random.randint(1, 999999):06d}"
        if sid not in existing_ids:
            return sid

def gen_subject_id(existing_ids_for_student: List[str]) -> str:
    # Unique 3-digit (per student), 001..999
    while True:
        sid = f"{random.randint(1, 999):03d}"
        if sid not in existing_ids_for_student:
            return sid

# ----------------------------- Menus: Student flows -----------------------------

def student_register(depth: int) -> None:
    say(depth, "Student Sign Up", C_GREEN)

    while True:
        email = ask(depth, "Email: ")
        password = ask(depth, "Password: ")
        if not (valid_email(email) and valid_password(password)):
            say(depth, "Incorrect email or password format", C_RED)
            continue
        say(depth, "email and password formats acceptable", C_YELLOW)

        # Duplication check
        students = Database.load_students()
        if any(s.email.lower() == email.lower() for s in students):
            fullname = email_to_name(email)
            say(depth, f"Student {fullname} already exists", C_RED)
            return  # back to Student menu

        # New student
        name = ask(depth, "Name: ")
        fullname = email_to_name(email)  # used for the message
        say(depth, f"Enrolling student {fullname}", C_YELLOW)

        new_id = gen_student_id([s.id for s in students])
        new_student = Student(new_id, name, email, password, [])
        students.append(new_student)
        Database.save_students(students)
        return  # back to Student menu

def student_login(depth: int) -> Optional[Student]:
    say(depth, "Student Sign In", C_GREEN)

    # Format loop
    while True:
        email = ask(depth, "Email: ")
        password = ask(depth, "Password: ")
        if not (valid_email(email) and valid_password(password)):
            say(depth, "Incorrect email or password format", C_RED)
            continue
        say(depth, "email and password formats acceptable", C_YELLOW)
        # Credential check
        students = Database.load_students()
        stu = next((s for s in students if s.email.lower() == email.lower()), None)
        if stu is None:
            say(depth, "Student does not exist", C_RED)
            return None
        if stu.password != password:
            say(depth, "Password incorrect", C_RED)
            return None
        return stu  # success

def student_change_password(depth: int, stu: Student) -> None:
    say(depth, "Updating Password", C_YELLOW)
    while True:
        new_pw = ask(depth, "New Password: ")
        if not valid_password(new_pw):
            say(depth, "Password format does not match", C_RED)
            continue
        break
    while True:
        conf = ask(depth, "Confirm Password: ")
        if conf != new_pw:
            say(depth, "Password does not match - try again", C_RED)
            continue
        # Update and persist
        students = Database.load_students()
        for s in students:
            if s.id == stu.id:
                s.password = new_pw
                Database.save_students(students)
                stu.password = new_pw
                return

def student_enrol_subject(depth: int, stu: Student) -> None:
    if not stu.can_enrol_more():
        say(depth, "Students are allowed to enrol in 4 subjects only", C_RED)
        return

    # Generate subject
    sid = gen_subject_id([s.id for s in stu.subjects])
    mark = random.randint(25, 100)
    grd = grade_from_mark(mark)

    say(depth, f"Enrolling in Subject-{sid}", C_YELLOW)

    # Append and persist
    students = Database.load_students()
    for s in students:
        if s.id == stu.id:
            s.subjects.append(Subject(sid, mark, grd))
            Database.save_students(students)
            # mirror in-memory
            stu.subjects.append(Subject(sid, mark, grd))
            break

    say(depth, f"You are now enrolled in {len(stu.subjects)} out of 4 subjects", C_YELLOW)

def student_show_subjects(depth: int, stu: Student) -> None:
    for sub in stu.subjects:
        say(depth, f"[Subject::{sub.id} -- mark = {sub.mark} -- grade = {sub.grade}]")

def student_remove_subject(depth: int, stu: Student) -> None:
    sid = ask(depth, "Remove Subject by ID: ")
    if not any(s.id == sid for s in stu.subjects):
        say(depth, "No subject found", C_RED)
        return

    # Remove in memory
    stu.subjects = [x for x in stu.subjects if x.id != sid]

    # Persist change
    students = Database.load_students()
    for s in students:
        if s.id == stu.id:
            s.subjects = stu.subjects
            break
    Database.save_students(students)

    say(depth, f"Droping Subject-{sid}", C_YELLOW)
    say(depth, f"You are now enrolled in {len(stu.subjects)} out of 4 subjects", C_YELLOW)


def student_course_menu(depth: int, stu: Student) -> None:
    while True:
        cmd = ask(depth, "Student Course Menu (c/e/r/s/x): ", C_SKY).lower()
        if cmd == "c":
            student_change_password(depth + 1, stu)
        elif cmd == "e":
            student_enrol_subject(depth + 1, stu)
        elif cmd == "r":
            student_remove_subject(depth + 1, stu)
        elif cmd == "s":
            student_show_subjects(depth + 1, stu)
        elif cmd == "x":
            return
        else:
            say(depth + 1, "Unknown command", C_RED)

def student_menu(depth: int) -> None:
    while True:
        cmd = ask(depth, "Student System (l/r/x)", C_SKY).lower()
        if cmd == "r":
            student_register(depth + 1)
        elif cmd == "l":
            stu = student_login(depth + 1)
            if stu:
                student_course_menu(depth + 2, stu)
        elif cmd == "x":
            return
        else:
            say(depth + 1, "Unknown command", C_RED)

# ----------------------------- Menus: Admin flows -----------------------------

def admin_clear(depth: int) -> None:
    say(depth, "Clearing students database", C_YELLOW)
    ans = ask(depth, "Are you sure you want to clear the database (Y)ES/(N)O: ", C_RED)
    if ans.strip().upper() == "Y":
        Database.clear()
        say(depth, "Clearing students database", C_YELLOW)

def admin_group_by_grade(depth: int) -> None:
    students = Database.load_students()

    buckets = {
        "N/A": [],
        "Z":   [],
        "P":   [],
        "C":   [],
        "D":   [],
        "HD":  [],
    }
    for s in students:
        avg = Student.from_dict(s.to_dict()).average_mark()
        if avg is None:
            buckets["N/A"].append(f"{s.name} :: {s.id}")
        else:
            g = grade_from_mark(int(round(avg)))
            buckets[g].append(f"{s.name} :: {s.id} --> GRADE: {g} - MARK: {avg:.2f}")

    # Print in required line-per-bucket format
    say(depth, f"N/A --> [{', '.join(buckets['N/A'])}]" if buckets["N/A"] else "N/A --> []")
    for k in ["Z", "P", "C", "D", "HD"]:
        line = f"{k} --> [{', '.join(buckets[k])}]" if buckets[k] else f"{k} --> []"
        say(depth, line)

def admin_group_pass_fail(depth: int) -> None:
    students = Database.load_students()
    buckets = {"N/A": [], "FAIL": [], "PASS": []}

    for s in students:
        avg = Student.from_dict(s.to_dict()).average_mark()
        if avg is None:
            buckets["N/A"].append(f"{s.name} :: {s.id}")
        else:
            g = "PASS" if avg >= 50.0 else "FAIL"
            grade_letter = grade_from_mark(int(round(avg)))
            buckets[g].append(f"{s.name} :: {s.id} --> GRADE: {grade_letter} - MARK: {avg:.2f}")

    say(depth, f"N/A -->[{', '.join(buckets['N/A'])}]" if buckets["N/A"] else "N/A -->[]")
    say(depth, f"FAIL -->[{', '.join(buckets['FAIL'])}]" if buckets["FAIL"] else "FAIL -->[]")
    say(depth, f"PASS -->[{', '.join(buckets['PASS'])}]" if buckets["PASS"] else "PASS -->[]")

def admin_remove_student(depth: int) -> None:
    sid = ask(depth, "Remove by ID: ")
    students = Database.load_students()
    idx = next((i for i, s in enumerate(students) if s.id == sid), None)
    if idx is None:
        say(depth, f"Student {sid} does not exist", C_RED)
        return
    # Remove and persist
    say(depth, f"Removing Student {sid} Account", C_YELLOW)
    del students[idx]
    Database.save_students(students)

def admin_show_students(depth: int) -> None:
    say(depth, "Student List", C_YELLOW)
    for s in Database.load_students():
        say(depth, f"{s.name} :: {s.id} --> Email: {s.email}")

def admin_menu(depth: int) -> None:
    while True:
        cmd = ask(depth, "Admin System (c/g/p/r/s/x): ", C_SKY).lower()
        if cmd == "c":
            admin_clear(depth + 1)
        elif cmd == "g":
            admin_group_by_grade(depth + 1)
        elif cmd == "p":
            admin_group_pass_fail(depth + 1)
        elif cmd == "r":
            admin_remove_student(depth + 1)
        elif cmd == "s":
            admin_show_students(depth + 1)
        elif cmd == "x":
            return
        else:
            say(depth + 1, "Unknown command", C_RED)

# ----------------------------- Top-level menu -----------------------------

def university_menu() -> None:
    Database.ensure_file()
    while True:
        cmd = ask(0, "University System: (A)dmin, (S)tudent, or X: ", C_SKY).lower()
        if cmd == "a":
            admin_menu(1)
        elif cmd == "s":
            student_menu(1)
        elif cmd == "x":
            say(0, "Thank You", C_YELLOW)
            return
        else:
            say(1, "Unknown command", C_RED)

# ----------------------------- Entry point -----------------------------

if __name__ == "__main__":
    try:
        university_menu()
    except KeyboardInterrupt:
        # Graceful exit on Ctrl+C
        print()
        say(0, "Thank You", C_YELLOW)
