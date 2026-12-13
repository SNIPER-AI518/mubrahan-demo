"""io_real.py — استيراد بيانات حقيقية من CSV/Excel بعناوين عربية أو إنجليزية (مع أسماء المواد)."""
import pandas as pd
import json, os
from acad import Data


def _norm(s):
    s = str(s).strip().lower()
    s = s.replace(" ", "").replace("_", "").replace("-", "")
    for a, b in (("أ","ا"),("إ","ا"),("آ","ا"),("ة","ه"),("ى","ي"),("ؤ","و")):
        s = s.replace(a, b)
    return s

SYN = {
 "id":       ["id","code","course","courseid","coursecode","subject","ماده","الكود","المقرر","رمز"],
 "name":     ["name","title","coursename","subjectname","الاسم","اسمالماده","المسمى","عنوان"],
 "size":     ["size","students","count","enrolled","number","enrollment","عدد","العدد","عددالطلاب"],
 "instructor":["instructor","teacher","professor","lecturer","faculty","مدرس","محاضر","استاذ"],
 "kind":     ["kind","type","category","نوع","النوع"],
 "room":     ["id","room","roomid","قاعه","القاعه","رقمالقاعه"],
 "capacity": ["capacity","seats","size","السعه","سعه","عددالمقاعد"],
 "group":    ["group","section","cohort","program","شعبه","مجموعه","الشعبه","المجموعه","البرنامج","التخصص"],
 "student":  ["student","studentid","sid","طالب","الطالب","رقمالطالب"],
 "course":   ["course","courseid","code","ماده","الماده","المقرر"],
}


def read_table(path):
    ext = os.path.splitext(path)[1].lower()
    df = pd.read_excel(path) if ext in (".xlsx", ".xls") else pd.read_csv(path)
    df.columns = [_norm(c) for c in df.columns]
    return df


def find_col(df, field):
    for c in df.columns:
        if c in SYN[field]:
            return c
    return None


def _find(dirpath, names):
    for n in names:
        p = os.path.join(dirpath, n)
        if os.path.exists(p):
            return p
    return None


def kind_norm(v):
    v = _norm(v)
    if v in ("lab", "laboratory", "مختبر", "معمل", "عملي"):
        return "lab"
    if v in ("lecture", "hall", "classroom", "class", "قاعه", "مدرج", "محاضره", "نظري"):
        return "hall"
    return "any"


def load_dir(dirpath):
    cfg = {}
    for name in ("config.json", "settings.json"):
        p = os.path.join(dirpath, name)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                cfg = json.load(f)
            break
    days, periods = cfg.get("days"), cfg.get("periods")
    if isinstance(days, int):
        days = [f"D{i+1}" for i in range(days)]
    if isinstance(periods, int):
        periods = [f"P{i+1}" for i in range(periods)]
    days = days or ["D1", "D2", "D3", "D4", "D5"]
    periods = periods or ["P1", "P2", "P3", "P4"]

    cp = _find(dirpath, ("courses.csv", "courses.xlsx"))
    rp = _find(dirpath, ("rooms.csv", "rooms.xlsx"))
    if not cp or not rp:
        raise FileNotFoundError("need courses.csv and rooms.csv in " + dirpath)

    cdf, rdf = read_table(cp), read_table(rp)
    c_id, c_sz = find_col(cdf, "id"), find_col(cdf, "size")
    if not c_id or not c_sz:
        raise ValueError(f"courses needs id + size columns, got {list(cdf.columns)}")
    c_ins, c_kd = find_col(cdf, "instructor"), find_col(cdf, "kind")
    c_nm = find_col(cdf, "name")
    courses = []
    for _, r in cdf.iterrows():
        courses.append({"id": str(r[c_id]), "size": int(r[c_sz]),
                        "name": (str(r[c_nm]).strip() if c_nm and pd.notna(r[c_nm])
                                 else str(r[c_id])),
                        "instructor": (str(r[c_ins]) if c_ins and pd.notna(r[c_ins]) else None),
                        "kind": (kind_norm(r[c_kd]) if c_kd and pd.notna(r[c_kd]) else "any")})

    r_id, r_cp = find_col(rdf, "room"), find_col(rdf, "capacity")
    if not r_id or not r_cp:
        raise ValueError(f"rooms needs id + capacity columns, got {list(rdf.columns)}")
    r_kd = find_col(rdf, "kind")
    rooms = [{"id": str(r[r_id]), "capacity": int(r[r_cp]),
              "kind": (kind_norm(r[r_kd]) if r_kd and pd.notna(r[r_kd]) else "any")}
             for _, r in rdf.iterrows()]

    enroll = {}
    ep = _find(dirpath, ("enrollments.csv", "enrollments.xlsx",
                         "enroll.csv", "enroll.xlsx"))
    gp = _find(dirpath, ("groups.csv", "groups.xlsx", "sections.csv"))
    if ep:
        edf = read_table(ep)
        s_c, c_c = find_col(edf, "student"), find_col(edf, "course")
        if not s_c or not c_c:
            raise ValueError(f"enrollments needs student + course, got {list(edf.columns)}")
        for _, r in edf.iterrows():
            enroll.setdefault(str(r[s_c]), []).append(str(r[c_c]))
    elif gp:
        gdf = read_table(gp)
        c_c, g_c = find_col(gdf, "course"), find_col(gdf, "group")
        if not c_c or not g_c:
            raise ValueError(f"groups needs course + group, got {list(gdf.columns)}")
        groups = {}
        for _, r in gdf.iterrows():
            groups.setdefault(str(r[g_c]), []).append(str(r[c_c]))
        for gid, cs in groups.items():
            enroll[f"group_{gid}"] = sorted(set(cs))
    else:
        raise FileNotFoundError("need enrollments.csv or groups.csv")

    d = {"days": days, "periods": periods, "rooms": rooms,
         "courses": courses, "enrollments": enroll}
    if cfg.get("max_per_day"):
        d["max_per_day"] = int(cfg["max_per_day"])
    if cfg.get("blocked_days"):
        d["blocked_days"] = list(cfg["blocked_days"])
    if cfg.get("blocked_slots"):
        d["blocked_slots"] = [list(x) for x in cfg["blocked_slots"]]
    return Data(d)


def make_sample(dirpath):
    import random
    os.makedirs(dirpath, exist_ok=True)
    rnd = random.Random(3)
    n_courses, n_rooms, n_groups = 80, 10, 8
    rooms = [(f"R{i+1}", rnd.choice([40, 80, 120, 200]), "lab" if i % 5 == 0 else "any")
             for i in range(n_rooms)]
    courses = [(f"C{i+1}", rnd.choice([30, 60, 100, 150]),
                f"I{(i % 20)+1}", "lab" if i % 9 == 0 else "lecture")
               for i in range(n_courses)]
    with open(os.path.join(dirpath, "rooms.csv"), "w", encoding="utf-8-sig") as f:
        f.write("id,capacity,kind\n")
        for r in rooms:
            f.write(f"{r[0]},{r[1]},{r[2]}\n")
    with open(os.path.join(dirpath, "courses.csv"), "w", encoding="utf-8-sig") as f:
        f.write("id,size,instructor,kind\n")
        for c in courses:
            f.write(f"{c[0]},{c[1]},{c[2]},{c[3]}\n")
    with open(os.path.join(dirpath, "groups.csv"), "w", encoding="utf-8-sig") as f:
        f.write("course,group\n")
        step = n_courses // n_groups
        width = step + 2
        for g in range(n_groups):
            start = g * step
            for j in range(width):
                cid = courses[(start + j) % n_courses][0]
                f.write(f"{cid},G{g+1}\n")
    with open(os.path.join(dirpath, "config.json"), "w", encoding="utf-8") as f:
        json.dump({"days": ["السبت","الأحد","الاثنين","الثلاثاء","الأربعاء"],
                   "periods": 4, "max_per_day": None}, f, ensure_ascii=False, indent=2)
    return dirpath