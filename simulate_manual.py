"""simulate_manual.py — يولّد جدولاً يدوياً (greedy) يحاكي عمل موظف Excel."""
import csv, random
from io_real import load_dir

def main():
    data = load_dir("real_university")
    rnd = random.Random(42)
    
    # خوارزمية greedy بسيطة: كل مادة في أول خانة متاحة
    schedule = []
    used_slots = {}  # (day, period, room) -> course
    instructor_slots = {}  # (day, period, instructor) -> course
    group_slots = {}  # (day, period, group) -> course
    
    for c in data.courses:
        placed = False
        for day in data.days:
            for period in data.periods:
                slot_idx = data.days.index(day) * len(data.periods) + data.periods.index(period)
                if data.is_blocked(slot_idx):
                    continue
                for room in data.rooms:
                    # تحقق النوع
                    if c.get("kind") == "lab" and room.get("kind") != "lab":
                        continue
                    if c.get("kind") != "lab" and room.get("kind") == "lab":
                        continue
                    # تحقق السعة
                    if room["capacity"] < c["size"]:
                        continue
                    # تحقق عدم التكرار
                    if (day, period, room["id"]) in used_slots:
                        continue
                    if (day, period, c.get("instructor")) in instructor_slots:
                        continue
                    # تحقق الشُعب
                    groups = [g for g, cs in data.enroll.items() if c["id"] in cs]
                    conflict = False
                    for g in groups:
                        if (day, period, g) in group_slots:
                            conflict = True
                            break
                    if conflict:
                        continue
                    # ضع المادة
                    schedule.append({"day": day, "period": period, "course": c["id"],
                                    "name": c.get("name", ""), "instructor": c.get("instructor", ""),
                                    "room": room["id"], "capacity": room["capacity"],
                                    "size": c["size"]})
                    used_slots[(day, period, room["id"])] = c["id"]
                    instructor_slots[(day, period, c.get("instructor"))] = c["id"]
                    for g in groups:
                        group_slots[(day, period, g)] = c["id"]
                    placed = True
                    break
                if placed:
                    break
            if placed:
                break
        if not placed:
            print(f"⚠ تعذّر جدولة {c['id']} ({c['name']})")
    
    with open("manual_schedule.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, ["day", "period", "course", "name", "instructor", "room", "capacity", "size"])
        w.writeheader()
        w.writerows(schedule)
    
    print(f"جدول يدوي (greedy): {len(schedule)} مادة")
    print(f"كُتب: manual_schedule.csv")
    print(f"\nالآن قارن:")
    print(f"  python validate_schedule.py --data real_university --schedule out_schedule.csv --out verdict_mubrahan.json")
    print(f"  python validate_schedule.py --data real_university --schedule manual_schedule.csv --out verdict_manual.json")


if __name__ == "__main__":
    main()