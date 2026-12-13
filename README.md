# مُبرهَن — عدة التحقق العلنية (mubrahan-demo)

> «الجامعة لا تحتاج جدولاً آخر. تحتاج جدولاً موثوقاً.»

هذا المستودع يحتوي **عدة التحقق** لا المحرك: بيانات اختبار، مولّداتها،
الحَكَم المستقل، الجداول التي أنتجها المحرك كأدلة (`evidence/`)، ومواد العرض (`sales/`).
**محرك الجدولة (CP-SAT + LNS) وواجهة المنتج مغلقان بترخيص تجاري.**

## تحقق بنفسك من أرقامنا (بدون محركنا)

```bash
pip install pandas
python validate_schedule.py --data real_university --schedule evidence/real/schedule.csv --out verdict_real.json
python validate_schedule.py --data scale --schedule evidence/scale/schedule.csv --out verdict_scale.json
type verdict_real.json   # total: 0
type verdict_scale.json  # total: 0
```

## الأرقام الموثقة (ديسمبر 2026 · إعدادات: time=300 workers=4 rounds=30)

| الحالة | الحجم | الزمن | العدالة | الهدر | الفجوة | خروقات الحَكَم |
|---|---|---|---|---|---|---|
| واقعية | 48 مقرراً · 24 قاعة · 10 شُعب | ~0.65 ث | 3 (OPTIMAL) | 600 = الحدّ الأدنى | 0.0% | 0 |
| ضغط | 300 مقرر · 60 قاعة · 40 شعبة | ~12 ث | 2 (OPTIMAL) | 3410 = الحدّ الأدنى | 0.0% | 0 |

مقارنة عادلة: جدول يدوي محاكى (greedy) على نفس البيانات = 0 خروقات أيضاً،
لكن عدالة 6 حصص/يوم وهدر 2650 مقعداً. تفوقنا في العدالة والهدر والإثبات، لا في «أخطاء الخصم».

```bash
python simulate_manual.py
python validate_schedule.py --data real_university --schedule manual_schedule.csv --out verdict_manual.json
```

## حدود معلنة
- إعدادات بحث أخف تعطي هدراً أعلى بفجوة معلنة (مثلاً 0.59% في scale)؛ كل رقم يُنشر مع إعداداته.
- حظر فترة واحدة من يوم يقلّص إزاحات التدوير الأسبوعي الآمنة (1 من 6)؛ حظر يوم كامل يبقيها 6/6.
- قصة الصدق كاملة (عِلّتان كشفهما حَكَمنا وأصلحناهما): `sales/landing.html`

## الصفحة الحية
https://sniper-ai518.github.io/mubrahan-demo/sales/landing.html

## الترخيص
Apache-2.0 لهذه العدة العلنية. المحرك والواجهة والدعم: ترخيص تجاري منفصل.