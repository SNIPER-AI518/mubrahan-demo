"""validate_schedule.py — الحَكَم المستقل: يفحص أي جدول ويعدّ الخروقات (CLI + استدعاء داخلي)."""
import sys
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import csv, json, argparse
from collections import defaultdict
from io_real import load_dir

COL = {"course": ["course", "المادة", "رمز", "code"],
       "day": ["day", "اليوم"],
       "period": ["period", "الفترة"],
       "room": ["room", "القاعة"]}


def pick(row, field):
    for k in row:
        if k and k.strip() in COL[field]:
            return row[k]
    return None


def verify(data, rows):
    """rows: قائمة (course, day, period, room). يرجع {"total","detail","waste","K"}."""
    P = data.P
    cap = {r["id"]: r["capacity"] for r in data.rooms}
    rkind = {r["id"]: r.get("kind", "any") for r in data.rooms}
    ins = {c["id"]: c.get("instructor") for c in data.courses}
    size = {c["id"]: c["size"] for c in data.courses}
    ckind = {c["id"]: c.get("kind", "any") for c in data.courses}
    cohorts = data.cohorts()
    V = defaultdict(list)
    seen = defaultdict(int)
    slot_room = defaultdict(list); slot_ins = defaultdict(list); slot_grp = defaultdict(list)
    for c, d, p, rm in rows:
        if c not in size: V["unknown_course"].append(c); continue
        if rm not in cap: V["unknown_room"].append(rm); continue
        if d not in data.days: V["unknown_day"].append(d); continue
        if p not in data.periods: V["unknown_period"].append(p); continue
        seen[c] += 1
        s = data.days.index(d) * P + data.periods.index(p)
        if data.is_blocked(s): V["blocked_slot"].append(f"{c}@{d}/{p}")
        if size[c] > cap[rm]: V["capacity"].append(f"{c}({size[c]})>{rm}({cap[rm]})")
        if ckind[c] == "lab" and rkind.get(rm, "any") not in ("lab", "any"):
            V["kind"].append(f"{c}(lab) في {rm}")
        slot_room[(d, p, rm)].append(c)
        if ins[c]: slot_ins[(d, p, ins[c])].append(c)
        for sig in cohorts:
            if c in sig: slot_grp[(d, p, sig)].append(c)
    for c, n in seen.items():
        if n > 1: V["duplicate"].append(f"{c}×{n}")
    for k, v in slot_room.items():
        if len(v) > 1: V["room_clash"].append(f"{k}: {v}")
    for k, v in slot_ins.items():
        if len(v) > 1: V["instructor_clash"].append(f"{k[2]}: {v}")
    for k, v in slot_grp.items():
        if len(v) > 1: V["group_clash"].append(f"{k[0]}/{k[1]}: {len(v)} مواد")
    unsched = [c for c in data.cids if seen[c] == 0]
    if unsched: V["unscheduled"] = unsched
    waste = sum(cap[rm] - size[c] for c, d, p, rm in rows if c in size and rm in cap)
    per = defaultdict(int)
    for c, d, p, rm in rows:
        for sig in cohorts:
            if c in sig: per[(sig, d)] += 1
    K = max(per.values()) if per else 0
    return {"total": sum(len(v) for v in V.values()), "detail": dict(V),
            "waste": waste, "K": K}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--schedule", required=True)
    ap.add_argument("--out", default="verdict.json")
    a = ap.parse_args()
    data = load_dir(a.data)
    rows, assumed = [], False
    with open(a.schedule, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            c = (pick(r, "course") or "").strip()
            d = (pick(r, "day") or "").strip()
            p = (pick(r, "period") or "").strip()
            rm = (pick(r, "room") or "").strip()
            if not p and data.periods:
                p = data.periods[0]; assumed = True
            rows.append((c, d, p, rm))
    v = verify(data, rows)
    print("=" * 56)
    print(f"الحَكَم المستقل يفحص: {a.schedule}")
    if assumed:
        print("ملاحظة: الجدول لا يحدد الفترة — افترضنا الفترة الأولى لكل الصفوف.")
    print(f"الصفوف: {len(rows)} | الهدر: {v['waste']} | أقصى حمل يومي لشعبة: {v['K']}")
    if v["total"] == 0:
        print("✅ صفر خروقات — الجدول صالح لكل القيود.")
    else:
        print(f"❌ مجموع الخروقات: {v['total']}")
        for k, val in v["detail"].items():
            print(f"   - {k}: {len(val)} | أمثلة: {val[:3]}")
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(v, f, ensure_ascii=False, indent=2)
    print(f"كُتب: {a.out}")
    return 1 if v["total"] else 0


if __name__ == "__main__":
    sys.exit(main())