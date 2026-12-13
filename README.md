# Unified Smart Money Concept

เครื่องมือวิจัย SMC + ICT สำหรับ sniper scalping บนข้อมูลย้อนหลัง

- [Take 1 — source review และ workflow](docs/SMC_ICT_Take_1.docx)
- [Take 2 — เครื่องมือ ปฏิทินข่าว และโครงสร้างข้อมูล](docs/TAKE_2.md)
- [Obsidian vault](vault/Home.md)
- [USD calendar snapshot](data/us_macro_snapshot_2026-12-13.csv)

```sh
python3 take1_workflow.py --fixture --mode AUTO_DEMO --journal journal.csv
```

ใช้ Python 3.10+ และ timezone database สำหรับ replay โปรแกรมสร้างไฟล์ journal ใหม่ทุกครั้ง
