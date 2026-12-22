# -*- coding: utf-8 -*-
"""
校园智伴 · 业务服务后端
=====================================
毕业设计配套服务：为 Dify 自定义工具提供真实业务数据。

包含模块：
  1. 信息服务：课表查询、馆藏检索、绩点计算
  2. 二手交易：发布商品、检索商品、购买下单
  3. 跑腿服务：发布任务、接单、我的订单

启动方式：
  pip install flask
  python app.py
  默认地址 http://127.0.0.1:5000
"""

import os
import sqlite3
import datetime
from flask import Flask, request, jsonify, g

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "campus.db")

app = Flask(__name__)
app.json.ensure_ascii = False


# ---------------------------------------------------------------- 数据库基础

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@app.after_request
def add_cors(resp):
    """允许 Dify 与本机演示页跨域调用。"""
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return resp


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    student_no  TEXT UNIQUE NOT NULL,
    name        TEXT NOT NULL,
    phone       TEXT,
    created_at  TEXT
);

CREATE TABLE IF NOT EXISTS items (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    price       REAL NOT NULL,
    condition   TEXT,
    description TEXT,
    seller_no   TEXT NOT NULL,
    status      TEXT DEFAULT 'on_sale',
    created_at  TEXT
);

CREATE TABLE IF NOT EXISTS errands (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    content      TEXT NOT NULL,
    reward       REAL NOT NULL,
    deadline     TEXT,
    publisher_no TEXT NOT NULL,
    taker_no     TEXT,
    status       TEXT DEFAULT 'open',
    created_at   TEXT
);

CREATE TABLE IF NOT EXISTS orders (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    order_type TEXT NOT NULL,
    ref_id     INTEGER NOT NULL,
    title      TEXT,
    buyer_no   TEXT NOT NULL,
    amount     REAL,
    status     TEXT,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS courses (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    week    INTEGER,
    day     TEXT,
    start   TEXT,
    end     TEXT,
    name    TEXT,
    room    TEXT
);

CREATE TABLE IF NOT EXISTS books (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    title    TEXT,
    author   TEXT,
    location TEXT,
    status   TEXT
);
"""


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.executescript(SCHEMA)
    cur = db.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] == 0:
        seed(db)
    db.commit()
    db.close()


def seed(db):
    """初始化演示数据。"""
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    db.executemany(
        "INSERT INTO users(student_no,name,phone,created_at) VALUES(?,?,?,?)",
        [
            ("20230101", "张明", "13800000001", now),
            ("20230102", "李婷", "13800000002", now),
            ("20230103", "王浩", "13800000003", now),
        ],
    )

    # 一周课表（第 1-16 周通用，演示用第 5 周）
    course_rows = [
        (5, "周一", "08:00", "09:40", "高等数学", "教三301"),
        (5, "周二", "14:00", "15:40", "大学英语", "外教楼205"),
        (5, "周三", "10:00", "11:40", "数据结构", "信息楼402"),
        (5, "周四", "08:00", "09:40", "数据结构实验", "信息楼机房2"),
        (5, "周五", "16:00", "17:40", "体育", "东区操场"),
    ]
    for w in (4, 5, 6):
        for r in course_rows:
            db.execute(
                "INSERT INTO courses(week,day,start,end,name,room) VALUES(?,?,?,?,?,?)",
                (w, r[1], r[2], r[3], r[4], r[5]),
            )

    db.executemany(
        "INSERT INTO books(title,author,location,status) VALUES(?,?,?,?)",
        [
            ("三体", "刘慈欣", "三楼文学区 A247", "可借"),
            ("三体Ⅱ 黑暗森林", "刘慈欣", "三楼文学区 A248", "已借出"),
            ("数据结构与算法分析", "Mark Allen Weiss", "四楼计算机区 C112", "可借"),
            ("高等数学（上册）", "同济大学数学系", "四楼理科区 D203", "可借"),
        ],
    )

    db.executemany(
        "INSERT INTO items(title,price,condition,description,seller_no,status,created_at) VALUES(?,?,?,?,?,?,?)",
        [
            ("大学英语四级词汇书", 15.0, "九成新", "只翻过前 20 页，无笔记", "20230102", "on_sale", now),
            ("宿舍小台灯", 25.0, "八成新", "护眼款，可调三档亮度", "20230103", "on_sale", now),
            ("自行车", 180.0, "七成新", "毕业出，链条刚上过油", "20230101", "on_sale", now),
            ("考研数学真题", 20.0, "全新", "买重了，未拆封", "20230102", "on_sale", now),
        ],
    )

    db.executemany(
        "INSERT INTO errands(content,reward,deadline,publisher_no,taker_no,status,created_at) VALUES(?,?,?,?,?,?,?)",
        [
            ("帮忙从菜鸟驿站取一个快递送到 3 号宿舍楼", 3.0, "今天 20:00", "20230101", None, "open", now),
            ("代买一份食堂二楼的黄焖鸡米饭", 4.0, "今天 12:30", "20230102", None, "open", now),
        ],
    )


# ---------------------------------------------------------------- 工具函数

def ok(data, msg="操作成功"):
    return jsonify({"success": True, "message": msg, "data": data})


def fail(msg):
    return jsonify({"success": False, "message": msg, "data": None}), 200


def now_str():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


# ---------------------------------------------------------------- 信息服务

@app.get("/api/schedule")
def api_schedule():
    """查询指定周次课表。参数：week"""
    week = request.args.get("week", 5, type=int)
    rows = get_db().execute(
        "SELECT day,start,end,name,room FROM courses WHERE week=? ORDER BY id", (week,)
    ).fetchall()
    if not rows:
        return fail("第 %d 周没有查询到课程安排" % week)
    courses = [dict(r) for r in rows]
    return ok({"week": week, "count": len(courses), "courses": courses})


@app.get("/api/books")
def api_books():
    """按关键词检索馆藏。参数：q"""
    q = request.args.get("q", "").strip()
    if not q:
        return fail("请提供书名关键词")
    rows = get_db().execute(
        "SELECT title,author,location,status FROM books WHERE title LIKE ? OR author LIKE ?",
        ("%" + q + "%", "%" + q + "%"),
    ).fetchall()
    if not rows:
        return fail("馆藏中没有检索到《%s》" % q)
    return ok({"keyword": q, "count": len(rows), "books": [dict(r) for r in rows]})


GPA_TABLE = [(90, 4.0), (85, 3.5), (80, 3.0), (75, 2.5), (70, 2.0), (65, 1.5), (60, 1.0)]


def score_to_gpa(score):
    for low, gpa in GPA_TABLE:
        if score >= low:
            return gpa
    return 0.0


@app.post("/api/gpa")
def api_gpa():
    """计算平均绩点。请求体：{"scores":[{"name":"数学","score":90}]}"""
    body = request.get_json(silent=True) or {}
    scores = body.get("scores") or []
    if not scores:
        return fail("请提供课程成绩列表")
    details = []
    total = 0.0
    for item in scores:
        try:
            s = float(item.get("score"))
        except (TypeError, ValueError):
            return fail("成绩格式不正确：%s" % item)
        gpa = score_to_gpa(s)
        details.append({"name": item.get("name", "课程"), "score": s, "gpa": gpa})
        total += gpa
    avg = round(total / len(details), 2)
    return ok({"details": details, "gpa": avg, "scale": "4 分制"})


# ---------------------------------------------------------------- 二手交易

@app.post("/api/items")
def api_publish_item():
    """发布二手商品。请求体：title, price, condition, description, seller_no"""
    body = request.get_json(silent=True) or {}
    title = (body.get("title") or "").strip()
    price = body.get("price")
    seller = (body.get("seller_no") or "").strip()
    if not title:
        return fail("商品名称不能为空")
    if price is None:
        return fail("请提供商品价格")
    if not seller:
        return fail("请提供卖家学号")
    db = get_db()
    cur = db.execute(
        "INSERT INTO items(title,price,condition,description,seller_no,status,created_at) VALUES(?,?,?,?,?,?,?)",
        (title, float(price), body.get("condition", "未标注"), body.get("description", ""), seller, "on_sale", now_str()),
    )
    db.commit()
    return ok({"item_id": cur.lastrowid, "title": title, "price": float(price)}, "商品发布成功")


@app.get("/api/items")
def api_search_items():
    """检索在售商品。参数：q, max_price"""
    q = request.args.get("q", "").strip()
    max_price = request.args.get("max_price", type=float)
    sql = "SELECT id,title,price,condition,description,seller_no FROM items WHERE status='on_sale'"
    args = []
    if q:
        sql += " AND (title LIKE ? OR description LIKE ?)"
        args += ["%" + q + "%", "%" + q + "%"]
    if max_price is not None:
        sql += " AND price <= ?"
        args.append(max_price)
    sql += " ORDER BY price ASC"
    rows = get_db().execute(sql, args).fetchall()
    if not rows:
        return fail("没有找到符合条件的在售商品")
    return ok({"count": len(rows), "items": [dict(r) for r in rows]})


@app.post("/api/items/<int:item_id>/buy")
def api_buy_item(item_id):
    """购买商品，生成订单。请求体：buyer_no"""
    body = request.get_json(silent=True) or {}
    buyer = (body.get("buyer_no") or "").strip()
    if not buyer:
        return fail("请提供买家学号")
    db = get_db()
    item = db.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()
    if item is None:
        return fail("商品不存在")
    if item["status"] != "on_sale":
        return fail("该商品已售出")
    if item["seller_no"] == buyer:
        return fail("不能购买自己发布的商品")
    db.execute("UPDATE items SET status='sold' WHERE id=?", (item_id,))
    cur = db.execute(
        "INSERT INTO orders(order_type,ref_id,title,buyer_no,amount,status,created_at) VALUES(?,?,?,?,?,?,?)",
        ("二手交易", item_id, item["title"], buyer, item["price"], "待线下交易", now_str()),
    )
    db.commit()
    return ok({"order_id": cur.lastrowid, "title": item["title"], "amount": item["price"]}, "下单成功，请与卖家联系")


# ---------------------------------------------------------------- 跑腿服务

@app.post("/api/errands")
def api_create_errand():
    """发布跑腿任务。请求体：content, reward, deadline, publisher_no"""
    body = request.get_json(silent=True) or {}
    content = (body.get("content") or "").strip()
    reward = body.get("reward")
    publisher = (body.get("publisher_no") or "").strip()
    if not content:
        return fail("任务内容不能为空")
    if reward is None:
        return fail("请提供悬赏金额")
    if not publisher:
        return fail("请提供发布者学号")
    db = get_db()
    cur = db.execute(
        "INSERT INTO errands(content,reward,deadline,publisher_no,taker_no,status,created_at) VALUES(?,?,?,?,?,?,?)",
        (content, float(reward), body.get("deadline", "不限"), publisher, None, "open", now_str()),
    )
    db.commit()
    return ok({"errand_id": cur.lastrowid, "content": content, "reward": float(reward)}, "跑腿任务发布成功")


@app.get("/api/errands")
def api_list_errands():
    """查询待接单任务。参数：status（open/all）"""
    status = request.args.get("status", "open")
    sql = "SELECT id,content,reward,deadline,publisher_no,status FROM errands"
    args = []
    if status != "all":
        sql += " WHERE status=?"
        args.append(status)
    sql += " ORDER BY reward DESC"
    rows = get_db().execute(sql, args).fetchall()
    if not rows:
        return fail("当前没有可接的跑腿任务")
    return ok({"count": len(rows), "errands": [dict(r) for r in rows]})


@app.post("/api/errands/<int:errand_id>/accept")
def api_accept_errand(errand_id):
    """接单。请求体：taker_no"""
    body = request.get_json(silent=True) or {}
    taker = (body.get("taker_no") or "").strip()
    if not taker:
        return fail("请提供接单人学号")
    db = get_db()
    task = db.execute("SELECT * FROM errands WHERE id=?", (errand_id,)).fetchone()
    if task is None:
        return fail("任务不存在")
    if task["status"] != "open":
        return fail("该任务已被接单")
    if task["publisher_no"] == taker:
        return fail("不能接自己发布的任务")
    db.execute("UPDATE errands SET taker_no=?, status='accepted' WHERE id=?", (taker, errand_id))
    cur = db.execute(
        "INSERT INTO orders(order_type,ref_id,title,buyer_no,amount,status,created_at) VALUES(?,?,?,?,?,?,?)",
        ("跑腿任务", errand_id, task["content"], taker, task["reward"], "进行中", now_str()),
    )
    db.commit()
    return ok({"order_id": cur.lastrowid, "content": task["content"], "reward": task["reward"]}, "接单成功")


# ---------------------------------------------------------------- 我的订单

@app.get("/api/orders")
def api_orders():
    """查询某用户的订单。参数：user"""
    user = request.args.get("user", "").strip()
    if not user:
        return fail("请提供学号")
    rows = get_db().execute(
        "SELECT order_type,title,amount,status,created_at FROM orders WHERE buyer_no=? ORDER BY id DESC",
        (user,),
    ).fetchall()
    if not rows:
        return fail("该学号暂无订单记录")
    return ok({"count": len(rows), "orders": [dict(r) for r in rows]})


@app.get("/")
def index():
    return jsonify({
        "service": "校园智伴业务服务",
        "version": "1.0",
        "endpoints": [
            "GET  /api/schedule?week=5",
            "GET  /api/books?q=三体",
            "POST /api/gpa",
            "POST /api/items",
            "GET  /api/items?q=台灯",
            "POST /api/items/<id>/buy",
            "POST /api/errands",
            "GET  /api/errands",
            "POST /api/errands/<id>/accept",
            "GET  /api/orders?user=20230102",
        ],
    })


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)
