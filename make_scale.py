"""make_scale.py — حالة ضغط واقعية (300 مقرر / 60 قاعة / 40 شعبة) لأخذ أرقام العرض."""
import os, csv, json, random


def main():
    d = "scale"
    os.makedirs(d, exist_ok=True)
    rnd = random.Random(42)
    days = ["السبت", "الأحد", "الاثنين", "الثلاثاء", "الأربعاء"]
    periods = ["8:00-9:30", "9:45-11:15", "11:30-1:00", "1:15-2:45", "3:00-4:30", "4:45-6:15"]
    rooms = []
    for i in range(48):
        rooms.append((f"H{i+1:02d}", rnd.choice([60, 80, 120, 150, 200, 250]), "lecture"))
    for i in range(12):
        rooms.append((f"L{i+1:02d}", rnd.choice([30, 40, 60, 80]), "lab"))
    courses = []
    for i in range(300):
        lab = (i % 6 == 0)
        courses.append({"id": f"C{i+1:04d}",
                        "size": rnd.choice([25, 35, 45, 60, 80, 110, 140]) if not lab
                                else rnd.choice([25, 35, 45, 60]),
                        "instructor": f"I{rnd.randint(1, 60):03d}",
                        "kind": "lab" if lab else "lecture"})
    groups = {}
    for g in range(40):
        groups[f"S{g+1:02d}"] = sorted(rnd.sample([c["id"] for c in courses],
                                                  rnd.randint(6, 9)))
    with open(os.path.join(d, "courses.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, ["id", "size", "instructor", "kind"]); w.writeheader(); w.writerows(courses)
    with open(os.path.join(d, "rooms.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["id", "capacity", "kind"])
        for r in rooms: w.writerow(r)
    with open(os.path.join(d, "groups.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["course", "group"])
        for g, cs in groups.items():
            for c in cs: w.writerow([c, g])
    with open(os.path.join(d, "config.json"), "w", encoding="utf-8") as f:
        json.dump({"days": days, "periods": periods, "max_per_day": 3},
                  f, ensure_ascii=False, indent=2)
    print(f"حالة الضغط في مجلد: {d} — 300 مقرر، 60 قاعة، 40 شعبة، 30 خانة")
    print("شغّل:")
    print("  python main.py --from-dir scale --lang ar --time 300 --workers 4 --rounds 30 --split")
    print("  python validate_schedule.py --data scale --schedule out_schedule.csv --out verdict_scale.json")


if __name__ == "__main__":
    main()