"""Small, read-only community preview with an explicit query catalog."""
from __future__ import annotations

import json
import re
import sqlite3
import unicodedata
import urllib.request
from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class Query:
    ar: str
    en: str
    sql: str
    columns: tuple[str, ...]


QUERIES = {
    "branches": Query("عدد الفروع", "Branch count", "SELECT COUNT(*) AS branches FROM branches", ("branches",)),
    "sales": Query("إجمالي المبيعات المدفوعة", "Paid sales total", "SELECT COALESCE(SUM(total_amount), 0) AS sales FROM orders WHERE status = 'paid' AND created_at >= ? AND created_at < ?", ("sales",)),
    "orders": Query("عدد الطلبات", "Order count", "SELECT COUNT(*) AS orders FROM orders WHERE created_at >= ? AND created_at < ?", ("orders",)),
    "branch_sales": Query("المبيعات لكل فرع", "Sales by branch", "SELECT b.name_ar AS branch, COALESCE(SUM(o.total_amount), 0) AS sales FROM branches b LEFT JOIN orders o ON b.id = o.branch_id AND o.status = 'paid' AND o.created_at >= ? AND o.created_at < ? GROUP BY b.id, b.name_ar ORDER BY sales DESC, branch", ("branch", "sales")),
    "refunded": Query("الطلبات المستردة", "Refunded orders", "SELECT COUNT(*) AS refunded FROM orders WHERE status = 'refunded' AND created_at >= ? AND created_at < ?", ("refunded",)),
    "average": Query("متوسط قيمة الطلب المدفوع", "Average paid order value", "SELECT COALESCE(ROUND(AVG(total_amount), 2), 0) AS average FROM orders WHERE status = 'paid' AND created_at >= ? AND created_at < ?", ("average",)),
}


def create_example_db(path: Path) -> None:
    """Create a new, deterministic, fictional database. Never overwrite."""
    if path.exists():
        raise FileExistsError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    try:
        conn.executescript("""
        CREATE TABLE branches(id INTEGER PRIMARY KEY, name_ar TEXT NOT NULL);
        CREATE TABLE orders(id INTEGER PRIMARY KEY, branch_id INTEGER NOT NULL REFERENCES branches(id),
          created_at TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('paid','cancelled','refunded')),
          total_amount INTEGER NOT NULL CHECK(total_amount >= 0));
        INSERT INTO branches VALUES (1,'صنعاء - فرع تجريبي'),(2,'عدن - فرع تجريبي'),(3,'تعز - فرع تجريبي');
        INSERT INTO orders VALUES
          (1,1,'2025-01-15','paid',10000),
          (2,2,'2025-06-05','paid',15000),
          (3,1,'2025-09-10','refunded',5000),
          (4,3,'2025-11-20','paid',7000),
          (5,1,'2026-10-10','paid',12000),
          (6,2,'2026-10-15','cancelled',4000),
          (7,1,'2026-11-02','paid',20000),
          (8,2,'2026-11-08','paid',22000),
          (9,3,'2026-11-15','refunded',8000),
          (10,3,'2026-11-20','paid',14000);
        """)
        conn.commit()
    finally:
        conn.close()


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    value = ''.join(c for c in value if not unicodedata.combining(c))
    return value.translate(str.maketrans("أإآى٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "اااي01234567890123456789"))


def date_range(question: str, today: date) -> tuple[str, str] | None:
    q = normalize(question)
    if "last month" in q or "الشهر الماضي" in q:
        year, month = (today.year-1, 12) if today.month == 1 else (today.year, today.month-1)
    else:
        years = re.findall(r"(?<!\d)(20\d{2})(?!\d)", q)
        if len(set(years)) > 1:
            return None
        year = int(years[0]) if years else None
        month = None
        # Exact aliases are matched as words where practical; multiword Arabic names are preserved.
        aliases = (("january","يناير","كانون الثاني"),("february","فبراير","شباط"),
                   ("march","مارس","اذار"),("april","ابريل","نيسان"),("may","مايو","ايار"),
                   ("june","يونيو","حزيران"),("july","يوليو","تموز"),("august","اغسطس","اب"),
                   ("september","سبتمبر","ايلول"),("october","اكتوبر","تشرين الاول"),
                   ("november","نوفمبر","تشرين الثاني"),("december","ديسمبر","كانون الاول"))
        found = [i for i, group in enumerate(aliases,1) if any(re.search(r"(?<!\w)"+re.escape(a)+r"(?!\w)",q) for a in group)]
        if len(found)>1:
            return None
        if found:
            month = found[0]
            if year is None:
                return None
        if year is None and ("this year" in q or "هذا العام" in q or "هذه السنة" in q):
            year = today.year
        if year is None:
            return None
    if month:
        y2,m2 = (year+1,1) if month==12 else (year,month+1)
        return date(year,month,1).isoformat(),date(y2,m2,1).isoformat()
    return date(year,1,1).isoformat(),date(year+1,1,1).isoformat()


def choose_intent(question: str) -> str | None:
    q=normalize(question)
    if any(fragment in q for fragment in ("per channel", "by channel", "each channel", "حسب القناة", "لكل قناة", "each product", "by product", "لكل منتج", "highest", "top ", "الاعلى", "افضل")):
        return None
    if ("branch" in q or "فروع" in q or "فرع" in q) and ("sales" in q or "مبيعات" in q):
        if any(x in q for x in ("by branch", "per branch", "each branch", "كل فرع", "لكل فرع")): return "branch_sales"
        return None
    if any(x in q for x in ("how many branches", "branch count", "عدد الفروع")): return "branches"
    if any(x in q for x in ("refunded", "مسترد", "مرتجع", "استرداد")) and any(x in q for x in ("count", "how many", "عدد", "كم")): return "refunded"
    if any(x in q for x in ("average order", "average paid order", "متوسط قيمة الطلب", "متوسط الطلب")): return "average"
    if any(x in q for x in ("total sales", "sales total", "اجمالي المبيعات", "مجموع المبيعات")): return "sales"
    if any(x in q for x in ("how many orders", "order count", "عدد الطلبات", "كم طلب")): return "orders"
    return None


def local_model_intent(question: str) -> str | None:
    """Optional local Ollama classification. No DB rows or schema are sent."""
    catalog = {k: {"ar":v.ar,"en":v.en} for k,v in QUERIES.items()}
    body = {"model":"qwen2.5:3b","stream":False,"format":"json","messages":[
        {"role":"system","content":"Classify a question into one catalog ID only if the entire requested computation fits it; otherwise use null. Output JSON with only intent. Do not generate SQL. Catalog: "+json.dumps(catalog,ensure_ascii=False)},
        {"role":"user","content":question}]}
    req=urllib.request.Request("http://127.0.0.1:11434/api/chat",data=json.dumps(body).encode(),headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=10) as response:
            result=json.loads(response.read(65536))
        answer=json.loads(result["message"]["content"])
        intent=answer.get("intent") if isinstance(answer,dict) else None
        return intent if isinstance(intent,str) and intent in QUERIES else None
    except (OSError,ValueError,KeyError,TypeError):
        return None


def ask(db: Path, question: str, *, today: date = date(2026,12,1), model: bool = False) -> dict:
    if not isinstance(question,str) or not question.strip() or len(question)>500:
        return {"ok":False,"message":"أدخل سؤالاً من 1 إلى 500 حرف. / Enter a question of 1–500 characters."}
    q=question.strip()
    intent=choose_intent(q)
    if intent is None and model:
        intent=local_model_intent(q)
    if intent is None:
        return {"ok":False,"message":"السؤال غير مدعوم في هذه النسخة. اختر سؤالاً من الأمثلة. / Pick one of the supported examples."}
    query=QUERIES[intent]
    params=() if intent=="branches" else date_range(q,today)
    if params is None:
        return {"ok":False,"message":"حدد شهراً وسنة أو سنة واحدة. / Specify a month and year, or a single year."}
    # The catalog is the only source of SQL. No model or user-text SQL is executed.
    uri=db.resolve().as_uri()+"?mode=ro"
    conn=sqlite3.connect(uri,uri=True,timeout=2)
    try:
        conn.execute("PRAGMA query_only=ON")
        rows=conn.execute(query.sql,params).fetchall()
    finally:
        conn.close()
    return {"ok":True,"intent":intent,"label_ar":query.ar,"label_en":query.en,"columns":query.columns,"rows":rows,"sql":query.sql,"parameters":params}
