from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import uuid
from typing import List, Optional
from contextlib import asynccontextmanager


from server.models import (
    User, UserCreate, UserLogin, CourseCreate, CourseUpdate,
    Course, Enrollment, LoginResp
)
from server.storage import (
    load_users, save_users, load_courses, save_courses,
    load_enrollments, save_enrollments, init_admin_if_need
)

app = FastAPI(title="校园选课管理系统API", version="1.0")
security = HTTPBearer()

# 内存存放token映射 (token -> username)，重启失效，简单token实现
token_store: dict[str, str] = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时执行
    init_admin_if_need()
    yield
    # 关闭时执行（需要再加逻辑才写这里）

app = FastAPI(title="校园选课管理系统API", lifespan=lifespan)


def get_current_user(cred: HTTPAuthorizationCredentials = Depends(security)) -> User:
    token = cred.credentials
    username = token_store.get(token)
    if not username:
        raise HTTPException(status_code=401, detail="未登录或token无效")
    users = load_users()
    user = next((u for u in users if u.username == username), None)
    if not user:
        raise HTTPException(status_code=401, detail="用户不存在")
    if not user.enabled:
        raise HTTPException(status_code=403, detail="账号已被停用")
    return user


def require_admin(user: User = Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return user


# ========== 登录接口 ==========
@app.post("/auth/login", response_model=LoginResp)
def login(body: UserLogin):
    users = load_users()
    u = next((x for x in users if x.username == body.username), None)
    if not u or u.password != body.password:
        raise HTTPException(status_code=400, detail="用户名或密码错误")
    if not u.enabled:
        raise HTTPException(status_code=403, detail="账号已被停用，无法登录")
    new_token = str(uuid.uuid4())
    token_store[new_token] = u.username
    return LoginResp(token=new_token, username=u.username, role=u.role)


@app.post("/auth/logout")
def logout(user: User = Depends(get_current_user)):
    # 清除该用户所有token（简化：遍历删除）
    to_del = [t for t, un in token_store.items() if un == user.username]
    for t in to_del:
        del token_store[t]
    return {"msg": "登出成功"}


# ========== 用户管理（管理员） ==========
@app.post("/admin/users", dependencies=[Depends(require_admin)])
def create_student(body: UserCreate):
    if body.role not in ("student", "admin"):
        raise HTTPException(400, detail="角色只能是student/admin")
    users = load_users()
    if any(u.username == body.username for u in users):
        raise HTTPException(400, detail="用户名(学号)不能重复")
    new_u = User(username=body.username, password=body.password, role=body.role, enabled=True)
    users.append(new_u)
    save_users(users)
    return {"msg": "创建成功", "username": new_u.username}


@app.get("/admin/users", dependencies=[Depends(require_admin)])
def list_students():
    users = load_users()
    return [{"username": u.username, "role": u.role, "enabled": u.enabled} for u in users]


@app.put("/admin/users/{username}/enable", dependencies=[Depends(require_admin)])
def toggle_user_enable(username: str, enable: bool):
    users = load_users()
    u = next((x for x in users if x.username == username), None)
    if not u:
        raise HTTPException(404, detail="用户不存在")
    u.enabled = enable
    save_users(users)
    status_text = "启用" if enable else "停用"
    return {"msg": f"账号{status_text}成功"}


# ========== 课程管理（管理员） ==========
@app.post("/admin/courses", dependencies=[Depends(require_admin)])
def create_course(body: CourseCreate):
    courses = load_courses()
    if any(c.course_id == body.course_id for c in courses):
        raise HTTPException(400, detail="课程编号不能重复")
    if body.status not in ("open", "closed"):
        raise HTTPException(400, detail="状态只能为 open / closed")
    new_c = Course(**body.model_dump())
    courses.append(new_c)
    save_courses(courses)
    return {"msg": "课程创建成功", "course_id": new_c.course_id}


@app.put("/admin/courses/{course_id}", dependencies=[Depends(require_admin)])
def update_course(course_id: str, body: CourseUpdate):
    courses = load_courses()
    c = next((x for x in courses if x.course_id == course_id), None)
    if not c:
        raise HTTPException(404, detail="课程不存在")
    update_data = body.model_dump(exclude_unset=True)
    for k, v in update_data.items():
        setattr(c, k, v)
    save_courses(courses)
    return {"msg": "课程修改成功"}


@app.delete("/admin/courses/{course_id}", dependencies=[Depends(require_admin)])
def delete_course(course_id: str):
    courses = load_courses()
    c = next((x for x in courses if x.course_id == course_id), None)
    if not c:
        raise HTTPException(404, detail="课程不存在")
    enrolls = load_enrollments()
    related = [e for e in enrolls if e.course_id == course_id]
    if len(related) > 0:
        # 有选课记录，提示风险，仍然允许删除
        pass
    courses.remove(c)
    save_courses(courses)
    # 删除关联选课记录
    new_enroll = [e for e in enrolls if e.course_id != course_id]
    save_enrollments(new_enroll)
    return {"msg": f"课程已删除，共清理{len(related)}条选课记录"}


@app.get("/admin/courses/{course_id}/enrolls", dependencies=[Depends(require_admin)])
def get_course_students(course_id: str):
    courses = load_courses()
    if not any(c.course_id == course_id for c in courses):
        raise HTTPException(404, detail="课程不存在")
    enrolls = load_enrollments()
    res = [e.username for e in enrolls if e.course_id == course_id]
    return {"course_id": course_id, "student_list": res}


# ========== 课程公开查询接口（登录后均可访问） ==========
@app.get("/courses")
def list_all_courses(
    q_name: Optional[str] = None,
    q_id: Optional[str] = None,
    q_teacher: Optional[str] = None,
    user: User = Depends(get_current_user)
):
    courses = load_courses()
    enrolls = load_enrollments()
    out = []
    for c in courses:
        count = sum(1 for e in enrolls if e.course_id == c.course_id)
        remain = c.capacity - count
        item = {
            "course_id": c.course_id,
            "course_name": c.course_name,
            "teacher": c.teacher,
            "credit": c.credit,
            "capacity": c.capacity,
            "current_selected": count,
            "remain_quota": remain,
            "status": c.status
        }
        out.append(item)
    # 搜索过滤
    if q_name:
        out = [x for x in out if q_name in x["course_name"]]
    if q_id:
        out = [x for x in out if q_id in x["course_id"]]
    if q_teacher:
        out = [x for x in out if q_teacher in x["teacher"]]
    return out


# ========== 学生选课退课接口 ==========
@app.post("/courses/{course_id}/enroll")
def enroll_course(course_id: str, user: User = Depends(get_current_user)):
    if user.role != "student":
        raise HTTPException(403, detail="只有学生可以选课")
    courses = load_courses()
    c = next((x for x in courses if x.course_id == course_id), None)
    if not c:
        raise HTTPException(404, detail="课程不存在")
    if c.status != "open":
        raise HTTPException(400, detail="选课失败：该课程关闭选课")
    enrolls = load_enrollments()
    # 不能重复选同一门课
    if any(e.username == user.username and e.course_id == course_id for e in enrolls):
        raise HTTPException(400, detail="选课失败：你已经选过该课程")
    selected_count = sum(1 for e in enrolls if e.course_id == course_id)
    if selected_count >= c.capacity:
        raise HTTPException(400, detail="选课失败：该课程已经满员。")
    new_e = Enrollment(username=user.username, course_id=course_id)
    enrolls.append(new_e)
    save_enrollments(enrolls)
    return {"msg": "选课成功"}


@app.delete("/courses/{course_id}/enroll")
def drop_course(course_id: str, user: User = Depends(get_current_user)):
    if user.role != "student":
        raise HTTPException(403, detail="只有学生可以退课")
    courses = load_courses()
    if not any(c.course_id == course_id for c in courses):
        raise HTTPException(404, detail="课程不存在")
    enrolls = load_enrollments()
    e = next((x for x in enrolls if x.username == user.username and x.course_id == course_id), None)
    if not e:
        raise HTTPException(400, detail="退课失败：你没有选择该课程")
    enrolls.remove(e)
    save_enrollments(enrolls)
    return {"msg": "退课成功，课程名额已恢复"}


@app.get("/me/courses")
def my_selected_courses(user: User = Depends(get_current_user)):
    if user.role != "student":
        raise HTTPException(403, detail="仅学生可用")
    enrolls = load_enrollments()
    my_enroll = [e for e in enrolls if e.username == user.username]
    courses = load_courses()
    result = []
    for e in my_enroll:
        c = next((x for x in courses if x.course_id == e.course_id), None)
        if c:
            result.append({
                "course_id": c.course_id,
                "course_name": c.course_name,
                "teacher": c.teacher,
                "credit": c.credit
            })
    return result


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
