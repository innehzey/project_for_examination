from pydantic import BaseModel, Field
from typing import Optional, List

# 用户相关模型
class UserCreate(BaseModel):
    username: str
    password: str
    role: str  # admin / student

class UserLogin(BaseModel):
    username: str
    password: str

# 课程创建修改模型
class CourseCreate(BaseModel):
    course_id: str
    course_name: str
    teacher: str
    credit: int
    capacity: int
    status: str = "closed"  # open / closed

class CourseUpdate(BaseModel):
    course_name: Optional[str] = None
    teacher: Optional[str] = None
    credit: Optional[int] = None
    capacity: Optional[int] = None
    status: Optional[str] = None

# 登录返回token
class LoginResp(BaseModel):
    token: str
    username: str
    role: str

# 简单内部用户存储对象
class User(BaseModel):
    username: str
    password: str
    role: str
    enabled: bool = True

class Course(BaseModel):
    course_id: str
    course_name: str
    teacher: str
    credit: int
    capacity: int
    status: str  # open / closed

class Enrollment(BaseModel):
    username: str
    course_id: str
