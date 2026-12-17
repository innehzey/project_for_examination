import json
import os
from typing import Dict, List
from server.models import User, Course, Enrollment

DATA_FOLDER = os.path.join(os.path.dirname(__file__), "data")
USER_FILE = os.path.join(DATA_FOLDER, "users.json")
COURSE_FILE = os.path.join(DATA_FOLDER, "courses.json")
ENROLL_FILE = os.path.join(DATA_FOLDER, "enrollments.json")


def ensure_data_dir():
    if not os.path.exists(DATA_FOLDER):
        os.makedirs(DATA_FOLDER)
    # 初始化空文件
    for fpath in [USER_FILE, COURSE_FILE, ENROLL_FILE]:
        if not os.path.exists(fpath):
            with open(fpath, "w", encoding="utf-8") as f:
                json.dump([], f, ensure_ascii=False, indent=2)


# User
def load_users() -> List[User]:
    ensure_data_dir()
    with open(USER_FILE, "r", encoding="utf-8") as f:
        raw = json.load(f)
    return [User(**item) for item in raw]


def save_users(users: List[User]):
    with open(USER_FILE, "w", encoding="utf-8") as f:
        json.dump([u.model_dump() for u in users], f, ensure_ascii=False, indent=2)


# Course
def load_courses() -> List[Course]:
    ensure_data_dir()
    with open(COURSE_FILE, "r", encoding="utf-8") as f:
        raw = json.load(f)
    return [Course(**item) for item in raw]


def save_courses(courses: List[Course]):
    with open(COURSE_FILE, "w", encoding="utf-8") as f:
        json.dump([c.model_dump() for c in courses], f, ensure_ascii=False, indent=2)


# Enrollment
def load_enrollments() -> List[Enrollment]:
    ensure_data_dir()
    with open(ENROLL_FILE, "r", encoding="utf-8") as f:
        raw = json.load(f)
    return [Enrollment(**item) for item in raw]


def save_enrollments(enrolls: List[Enrollment]):
    with open(ENROLL_FILE, "w", encoding="utf-8") as f:
        json.dump([e.model_dump() for e in enrolls], f, ensure_ascii=False, indent=2)


def init_admin_if_need():
    """初始化管理员账号 admin / admin123"""
    users = load_users()
    exist = any(u.username == "admin" for u in users)
    if not exist:
        admin_user = User(username="admin", password="admin123", role="admin", enabled=True)
        users.append(admin_user)
        save_users(users)
