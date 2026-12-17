import requests

BASE_URL = "http://127.0.0.1:8000"
token: str | None = None
role: str | None = None


def safe_request(method, url, **kwargs):
    """捕获网络异常，处理服务未启动"""
    headers = kwargs.pop("headers", {})
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        resp = requests.request(method, url, headers=headers, timeout=5, **kwargs)
    except requests.exceptions.ConnectionError:
        print("\n【错误】无法连接服务端，请确认FastAPI服务已经启动！")
        return None
    except requests.exceptions.Timeout:
        print("\n【错误】请求超时")
        return None
    return resp


def login():
    global token, role
    print("\n==== 用户登录 ====")
    username = input("用户名：").strip()
    password = input("密码：").strip()
    payload = {"username": username, "password": password}
    r = safe_request("POST", f"{BASE_URL}/auth/login", json=payload)
    if r is None:
        return
    if r.status_code != 200:
        print(f"登录失败：{r.json().get('detail')}")
        return
    data = r.json()
    token = data["token"]
    role = data["role"]
    print(f"登录成功！身份：{role}")


def logout():
    global token, role
    safe_request("POST", f"{BASE_URL}/auth/logout")
    token = None
    role = None
    print("已退出登录")


# 管理员菜单
def admin_menu():
    while True:
        print("\n===== 管理员菜单 =====")
        print("1. 创建学生")
        print("2. 查看学生列表")
        print("3. 启用或停用学生")
        print("4. 创建课程")
        print("5. 修改课程")
        print("6. 删除课程")
        print("7. 查看课程选课名单")
        print("8. 查看课程列表")
        print("9. 退出登录")
        opt = input("请选择：").strip()
        if opt == "1":
            un = input("新学生用户名(学号)：").strip()
            pw = input("密码：").strip()
            r = safe_request("POST", f"{BASE_URL}/admin/users", json={"username": un, "password": pw, "role": "student"})
            if r and r.status_code == 200:
                print(r.json()["msg"])
            elif r:
                print(r.json().get("detail"))
        elif opt == "2":
            r = safe_request("GET", f"{BASE_URL}/admin/users")
            if r and r.status_code == 200:
                lst = r.json()
                for u in lst:
                    status_str = "启用" if u["enabled"] else "停用"
                    print(f"用户名:{u['username']}, 角色:{u['role']}, 状态:{status_str}")
        elif opt == "3":
            un = input("要操作的用户名：").strip()
            s = input("输入1启用，0停用：").strip()
            enable_flag = s == "1"
            r = safe_request("PUT", f"{BASE_URL}/admin/users/{un}/enable", params={"enable": enable_flag})
            if r:
                print(r.json().get("msg", r.json().get("detail")))
        elif opt == "4":
            cid = input("课程编号：").strip()
            cname = input("课程名称：").strip()
            tea = input("任课教师：").strip()
            cr = int(input("学分：").strip())
            cap = int(input("课程容量：").strip())
            st = input("状态(open开放选课 / closed关闭选课)：").strip()
            body = {"course_id": cid, "course_name": cname, "teacher": tea, "credit": cr, "capacity": cap, "status": st}
            r = safe_request("POST", f"{BASE_URL}/admin/courses", json=body)
            if r:
                print(r.json().get("msg", r.json().get("detail")))
        elif opt == "5":
            cid = input("待修改课程编号：").strip()
            print("不修改项直接回车跳过")
            name = input("课程名称：").strip() or None
            tea = input("教师：").strip() or None
            cr_str = input("学分：").strip()
            cr = int(cr_str) if cr_str else None
            cap_str = input("容量：").strip()
            cap = int(cap_str) if cap_str else None
            st = input("状态open/closed：").strip() or None
            body = {}
            if name: body["course_name"] = name
            if tea: body["teacher"] = tea
            if cr is not None: body["credit"] = cr
            if cap is not None: body["capacity"] = cap
            if st: body["status"] = st
            r = safe_request("PUT", f"{BASE_URL}/admin/courses/{cid}", json=body)
            if r:
                print(r.json().get("msg", r.json().get("detail")))
        elif opt == "6":
            cid = input("要删除的课程编号：").strip()
            r = safe_request("DELETE", f"{BASE_URL}/admin/courses/{cid}")
            if r:
                print(r.json().get("msg", r.json().get("detail")))
        elif opt == "7":
            cid = input("课程编号：").strip()
            r = safe_request("GET", f"{BASE_URL}/admin/courses/{cid}/enrolls")
            if r and r.status_code == 200:
                data = r.json()
                print("选课学生：", data["student_list"])
        elif opt == "8":
            r = safe_request("GET", f"{BASE_URL}/courses")
            if r and r.status_code == 200:
                clist = r.json()
                for c in clist:
                    print(f"[{c['course_id']}] {c['course_name']} | {c['teacher']} |学分{c['credit']} |容量{c['capacity']} 已选{c['current_selected']} 剩余{c['remain_quota']} 状态:{c['status']}")
        elif opt == "9":
            logout()
            break
        else:
            print("无效选项")


# 学生菜单
def student_menu():
    while True:
        print("\n===== 学生菜单 =====")
        print("1. 查看全部课程")
        print("2. 搜索课程")
        print("3. 查看课程详情")
        print("4. 选择课程")
        print("5. 退选课程")
        print("6. 查看我的课程")
        print("7. 退出登录")
        opt = input("请选择：").strip()
        if opt == "1":
            r = safe_request("GET", f"{BASE_URL}/courses")
            if r and r.status_code == 200:
                clist = r.json()
                for c in clist:
                    print(f"[{c['course_id']}] {c['course_name']} | {c['teacher']} |学分{c['credit']} |容量{c['capacity']} 已选{c['current_selected']} 剩余{c['remain_quota']} 状态:{c['status']}")
        elif opt == "2":
            print("搜索条件不填直接回车跳过")
            qn = input("课程名：").strip() or None
            qid = input("课程编号：").strip() or None
            qt = input("教师姓名：").strip() or None
            params = {}
            if qn: params["q_name"] = qn
            if qid: params["q_id"] = qid
            if qt: params["q_teacher"] = qt
            r = safe_request("GET", f"{BASE_URL}/courses", params=params)
            if r and r.status_code == 200:
                res = r.json()
                for c in res:
                    print(f"[{c['course_id']}] {c['course_name']} | {c['teacher']} 剩余名额:{c['remain_quota']}")
        elif opt == "3":
            cid = input("输入课程编号查看详情：").strip()
            r = safe_request("GET", f"{BASE_URL}/courses", params={"q_id": cid})
            if r and r.status_code == 200:
                arr = r.json()
                if len(arr) > 0:
                    c = arr[0]
                    print("\n====课程详情====")
                    print(f"课程编号:{c['course_id']}")
                    print(f"课程名称:{c['course_name']}")
                    print(f"教师:{c['teacher']}")
                    print(f"学分:{c['credit']}")
                    print(f"课程容量:{c['capacity']}")
                    print(f"当前已选:{c['current_selected']}")
                    print(f"剩余名额:{c['remain_quota']}")
                    print(f"选课状态:{c['status']}")
                else:
                    print("没有找到该课程")
        elif opt == "4":
            cid = input("输入要选的课程编号：").strip()
            r = safe_request("POST", f"{BASE_URL}/courses/{cid}/enroll")
            if r is None:
                continue
            if r.status_code == 200:
                print(r.json()["msg"])
            else:
                print(r.json().get("detail"))
        elif opt == "5":
            cid = input("输入要退选的课程编号：").strip()
            r = safe_request("DELETE", f"{BASE_URL}/courses/{cid}/enroll")
            if r is None:
                continue
            if r.status_code == 200:
                print(r.json()["msg"])
            else:
                print(r.json().get("detail"))
        elif opt == "6":
            r = safe_request("GET", f"{BASE_URL}/me/courses")
            if r and r.status_code == 200:
                my = r.json()
                if len(my) == 0:
                    print("你还没有选择任何课程")
                for item in my:
                    print(f"{item['course_id']} | {item['course_name']} | {item['teacher']} | 学分{item['credit']}")
        elif opt == "7":
            logout()
            break
        else:
            print("无效选项")


def main():
    global token, role
    while True:
        print("\n===== 校园选课系统 =====")
        print("1. 登录")
        print("0. 退出")
        sel = input("请选择：").strip()
        if sel == "1":
            login()
            if token is not None:
                if role == "admin":
                    admin_menu()
                elif role == "student":
                    student_menu()
        elif sel == "0":
            print("程序结束")
            break
        else:
            print("输入错误")


if __name__ == "__main__":
    main()
