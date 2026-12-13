"""acad.py — نموذج بيانات الجدولة الأكاديمية + فحوص الاستحالة + التقسيم التلقائي."""
from collections import defaultdict

LAB_WORDS = ("lab", "مختبر", "معمل", "labo")
LECT_WORDS = ("lecture", "hall", "قاعة", "مدرج", "محاضرة")


def kind_norm(k):
    k = (k or "").strip().lower()
    if any(w in k for w in LAB_WORDS):
        return "lab"
    if any(w in k for w in LECT_WORDS):
        return "hall"
    return "any"


class Data:
    def __init__(self, d):
        self.days = list(d["days"])
        self.periods = list(d["periods"])
        self.rooms = [{"id": r["id"], "capacity": int(r["capacity"]),
                       "kind": kind_norm(r.get("kind"))} for r in d["rooms"]]
        self.courses = [{"id": c["id"], "name": c.get("name", c["id"]),
                         "size": int(c["size"]),
                         "instructor": c.get("instructor") or None,
                         "kind": kind_norm(c.get("kind"))} for c in d["courses"]]
        self.C = {c["id"]: c for c in self.courses}          # ← ما يتوقعه engine.py
        self.enroll = {g: list(cs) for g, cs in
                       (d.get("enrollments") or d.get("enroll") or {}).items()}
        self.max_per_day = d.get("max_per_day") or None
        self.blocked_days = set(d.get("blocked_days") or [])
        self.blocked_slots = {tuple(x) for x in (d.get("blocked_slots") or [])}
        self.D = len(self.days)
        self.P = len(self.periods)
        self.S = self.D * self.P
        self.R = len(self.rooms)
        self._cid = [c["id"] for c in self.courses]

    @property
    def cids(self):
        return list(self._cid)

    def slot_of(self, day, period):
        return self.days.index(day) * self.P + self.periods.index(period)

    def is_blocked(self, s):
        d, p = divmod(s, self.P)
        return (self.days[d] in self.blocked_days
                or (self.days[d], self.periods[p]) in self.blocked_slots)

    def validate(self):
        errs = []
        ids = set(self._cid)
        if len(ids) != len(self._cid):
            errs.append("معرفات مواد مكررة")
        rids = [r["id"] for r in self.rooms]
        if len(set(rids)) != len(rids):
            errs.append("معرفات قاعات مكررة")
        for c in self.courses:
            if c["size"] <= 0:
                errs.append(f"حجم غير صالح للمادة {c['id']}")
        for g, cs in self.enroll.items():
            for c in cs:
                if c not in ids:
                    errs.append(f"الشعبة {g} تشير لمادة غير موجودة: {c}")
        return errs

    def cohorts(self):
        seen = {}
        for g, cs in self.enroll.items():
            key = tuple(sorted(set(cs)))
            if key:
                seen[key] = True
        return list(seen.keys())

    def placements(self):
        """النطاق المسموح بترميز عدد صحيح: slot * R + room_index (عقد engine.py)."""
        pl = {}
        for c in self.courses:
            allow = []
            for s in range(self.S):
                if self.is_blocked(s):          # ← الخانات المحظورة خارج النطاق
                    continue
                for ri, r in enumerate(self.rooms):
                    if r["capacity"] < c["size"]:
                        continue
                    ck, rk = c["kind"], r["kind"]
                    if ck != "any" and rk != "any" and ck != rk:
                        continue
                    allow.append(s * self.R + ri)
            pl[c["id"]] = allow
        return pl

    def prechecks(self, co, pl):
        proofs = []
        free = [s for s in range(self.S) if not self.is_blocked(s)]
        T = len(free)
        for c in self.courses:
            if not pl[c["id"]]:
                proofs.append(("no_place", {"c": c["id"], "n": c["size"]}))
        for sig in co:
            if len(sig) > T:
                proofs.append(("clique", {"k": len(sig), "t": T}))
        if len(self.courses) > T * self.R:
            proofs.append(("too_many", {"c": len(self.courses), "cap": T * self.R}))
        if T == 0:
            proofs.append(("all_blocked", {}))
        edges = set()
        for sig in co:
            lst = sorted(sig)
            for i in range(len(lst)):
                for j in range(i + 1, len(lst)):
                    edges.add((lst[i], lst[j]))
        ins = set()
        byins = defaultdict(list)
        for c in self.courses:
            if c["instructor"]:
                byins[c["instructor"]].append(c["id"])
        for lst in byins.values():
            lst = sorted(lst)
            for i in range(len(lst)):
                for j in range(i + 1, len(lst)):
                    ins.add((lst[i], lst[j]))
        cl = [sig for sig in co if len(sig) > 1]
        for lst in byins.values():
            if len(lst) > 1:
                cl.append(tuple(sorted(lst)))
        return (len(proofs) == 0, proofs, sorted(edges), sorted(ins), cl)


def with_sections(data, max_sections=6):
    """تقسيم المادة الأكبر من أكبر قاعة مناسبة إلى أقسام (#1، #2، …)."""
    info, new_courses, split_map = [], [], {}
    for c in data.courses:
        caps = [r["capacity"] for r in data.rooms
                if c["kind"] == "any" or r["kind"] == "any" or r["kind"] == c["kind"]]
        biggest = max(caps) if caps else 0
        if not biggest or c["size"] <= biggest:
            new_courses.append(dict(c))
            continue
        n = min(max_sections, -(-c["size"] // biggest))
        base, rem = c["size"] // n, c["size"] % n
        secs = []
        for j in range(n):
            secs.append(f"{c['id']}#{j+1}")
            new_courses.append({"id": f"{c['id']}#{j+1}",
                                "name": f"{c.get('name', c['id'])} — مجموعة {j+1}",
                                "size": base + (1 if j < rem else 0),
                                "instructor": c["instructor"], "kind": c["kind"]})
        split_map[c["id"]] = secs
        info.append((c["id"], n))
    if not split_map:
        return data, info
    enroll = {}
    for g, cs in data.enroll.items():
        out = []
        for c in cs:
            out.extend(split_map.get(c, [c]))
        enroll[g] = out
    d = {"days": data.days, "periods": data.periods,
         "rooms": [dict(r) for r in data.rooms], "courses": new_courses,
         "enrollments": enroll, "max_per_day": data.max_per_day,
         "blocked_days": list(data.blocked_days),
         "blocked_slots": [list(x) for x in data.blocked_slots]}
    return Data(d), info