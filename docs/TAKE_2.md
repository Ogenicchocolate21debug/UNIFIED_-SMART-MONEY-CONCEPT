# Take 2 — SMC + ICT Sniper Scalping

## สิ่งที่ยืนยันแล้ว

Owner ใช้ SMC + ICT เทรดสั้นแบบ sniper scalping ใช้ TradingView ดูกราฟและ MT5 สำหรับเทรด และสนใจเก็บตัวอย่างช่วงประกาศข่าวเพื่อทดสอบแยก ข้อมูลนี้กำหนดโจทย์ของระบบ ส่วน timeframe, kill zone, ท่าเข้า, ระยะยืนยัน และเงื่อนไขออกของ Owner จะลง playbook ตามภาพกราฟจริงในรอบถัดไป กฎ sweep → break → FVG ของ Take 1 ยังเป็นตัวอย่างวิจัย

| รูปอ้างอิง | ใช้ทำอะไร |
|---|---|
| 1 และ 2 | ระบุชุด Obsidian Skills ทางการ และแนวทาง Markdown, Canvas, Bases, CLI |
| 3 | ยืนยันปลายทางรีโปโปรเจกต์แยก |
| รูปเทรด | รอภาพกราฟจริงเพื่อบันทึก symbol, timeframe, session, setup และจุด invalidation |

## งานที่รันได้

ตัวจำลอง Python ใช้ Take 1 เป็นฐานและเพิ่มการอ่าน snapshot ข่าวแบบ as-of เพื่อ tag แต่ละเหตุการณ์ใน journal เก็บ `NO_SNAPSHOT` ไว้แยกจาก `NO_MATCH_IN_SNAPSHOT` เพราะไฟล์เริ่มต้นมีเพียงบางประกาศของ USD

```sh
python3 news_calendar.py data/us_macro_snapshot_2026-12-13.csv --as-of 2026-12-13T00:30:00Z
python3 take1_workflow.py --fixture --mode AUTO_DEMO --journal journal.csv \
  --news data/us_macro_snapshot_2026-12-13.csv --news-currency USD
```

รายงานตารางข่าวแสดงเวลาไทย ใช้ timezone-aware UTC สำหรับ replay และเก็บสองเวลาแยกกัน คือเวลาที่ประกาศถูกกำหนดไว้กับเวลาที่ snapshot เริ่มใช้ได้ การเลื่อนหรือยกเลิกข่าวเพิ่ม revision ใหม่ด้วย event ID เดิม ณ เวลาที่ทราบ ลิงก์ข้อมูลต้นทางอยู่ใน CSV ช่วงค้นหาเริ่มต้น +/-5 นาทีเป็นป้ายวิเคราะห์และแก้ได้ด้วย `--news-window` ค่า `--news-currency` ใส่ซ้ำได้สำหรับคู่เงินที่รับผลสองฝั่ง ค่า tag อิง timestamp ของแท่งตามข้อมูล replay จึงต้องใช้ tick timestamp สำหรับวิเคราะห์ fill รอบประกาศระดับวินาที

| ข่าวที่บรรจุใน snapshot | เวลาไทยตามกำหนด |
|---|---|
| GDP ไตรมาส 3 และ Personal Income and Outlays / PCE | 23 ธ.ค. 2026, 20:30 |
| Employment Situation / NFP | 8 ม.ค. 2027, 20:30 |
| CPI | 13 ม.ค. 2027, 20:30 |
| FOMC | ปฏิทิน Fed ระบุประชุม 26–27 ม.ค. 2027 ให้เพิ่มแถวประกาศเมื่อยืนยันเวลาปล่อย |

แหล่งข่าว [BEA](https://www.bea.gov/news/schedule) · [BLS Employment Situation](https://www.bls.gov/schedule/news_release/empSit.htm) · [BLS CPI](https://www.bls.gov/schedule/news_release/cpi.htm) · [Federal Reserve](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm)

## Workflow สำหรับเดโม

1. **TradingView** ใช้ mark โครงสร้างและเก็บตัวอย่างกราฟ ต่อ webhook เป็น ingress สำหรับสัญญาณเมื่อกำหนด payload และสิทธิ์แล้ว ให้ Worker ตรวจรูปแบบ บันทึก idempotency key แล้วตอบกลับเร็ว เนื่องจาก TradingView จำกัดเวลารับคำตอบ 3 วินาที [Webhook docs](https://www.tradingview.com/support/solutions/43000529348-how-to-configure-webhook-alerts/)
2. **MT5** เก็บข้อมูลราคาของโบรกเกอร์ด้วย symbol mapping ชัดเจน เริ่มด้วย XAUUSD แล้วค่อยเพิ่ม BTC, คู่เงิน USD และ S&P 500 ตามชื่อ instrument ที่โบรกเกอร์ให้จริง Backtest ข่าวใช้ snapshot export เพราะ MT5 Strategy Tester เรียก Calendar API โดยตรงไม่ได้ เวลาต้นทางเป็นเวลา trade server และต้องแปลงโดยใช้ offset ของวันที่นั้น [MQL5](https://www.mql5.com/en/book/advanced/calendar)
3. **News replay** เก็บ revision, sources และสถานะข้อมูล แยกสถิติช่วงข่าวจากช่วงปกติ ควรแยกตาม release และเวลาเข้า/ออกจากประกาศ คำนวณ fill จาก bid/ask, spread ที่เปลี่ยน, slippage และความล่าช้าเมื่อมีข้อมูล tick ค่า fixed friction ของตัวจำลองยังใช้สำหรับ smoke test
4. **FTMO profile** พิจารณากติกาตามประเภทบัญชีและ instrument รายข่าว รวมถึง pending order, SL และ TP ที่ถูก fill ในช่วงจำกัด กฎ FTMO ทางการมีข้อยกเว้นตามประเภทและเฟส ยังไม่มีเส้นส่งคำสั่งหรือ rule engine สำหรับบัญชีจริง [FTMO](https://ftmo.com/faq/can-i-trade-news/)

## แผนคลังข้อมูล

| ชั้น | เจ้าของข้อมูลและงาน |
|---|---|
| Worker | รับ event และตรวจ schema, dedupe, ลงทะเบียน ingestion run, export เพื่อทบทวน |
| D1 | ปฏิทินหลาย revision และดัชนีผล replay เก็บ run ID, เวลา UTC, strategy version และ hash ของชุดข้อมูล มี DDL ต้นแบบใน `data/schema.sql` |
| R2 | ไฟล์ราคาดิบ, calendar snapshots, ภาพกราฟส่วนตัว และผล replay เก็บตาม run ID และ hash อ่านซ้ำจาก manifest ได้ |
| Notion AC1 | เสนอให้เป็นคลังอ้างอิงและดัชนีลิงก์ แบบอ่านเป็นหลัก |
| Notion AC2 | เสนอให้เป็นที่ทบทวนผลและบันทึกข้อสรุปของ Owner เชื่อมด้วย ID เดียวกับ D1 |
| Obsidian | Playbook ของ Owner, ตัวอย่างเข้าและงดเข้า, สมมติฐาน, และบทเรียนหลังเทรด ลิงก์ไปหลักฐานด้วย trade ID, run ID, event ID |

ให้ D1 เป็นแหล่งผลเชิงตัวเลขและ R2 เป็นแหล่งไฟล์หลักฐาน Notion ใช้เปิดดูและทบทวน Obsidian เก็บเหตุผลว่าเข้าไม้แบบไหนและจะทดสอบอะไรต่อ ให้ทั้งสองฝั่งอ้างอิงข้อมูลต้นทางโดยไม่ซิงก์ทับกันเอง ตัวอย่างในรีโปเป็น public seed ส่วนข้อมูลบัญชีและภาพการเทรดจริงให้อยู่ในคลังส่วนตัว สถานะรอบนี้คือ schema และตัวอย่างที่รันออฟไลน์ การ binding และเขียน Notion สองบัญชีต้องยืนยันปลายทางจริงก่อน

## Obsidian เป็นสมองที่สอง

เอา `vault/` ไปเปิดเป็น vault แล้วเริ่มจาก `Home.md` เขียนท่าหนึ่งเป็นหนึ่งโน้ตใน `playbook` ผูกบทเรียนหรือเคสที่สวนสมมติฐานกลับไปท่าเดิมผ่าน wikilink และใช้ `Playbook.base` ดูสถานะท่าว่ากำลังเก็บหลักฐานหรือผ่าน review แล้ว เวลาให้ agent ช่วยอ่าน ให้เปิดเพียงโฟลเดอร์ของ vault ที่ตั้งใจแชร์

ใช้ [Obsidian Skills ทางการ](https://github.com/obsidianmd/obsidian-skills) เป็นมาตรฐานอ้างอิงสำหรับ Markdown, Bases และ Canvas ส่วน [Obsidian CLI](https://help.obsidian.md/cli) ต้องมี Desktop เปิดอยู่ ส่วน [Headless](https://help.obsidian.md/headless) ใช้ตามบริการ Obsidian ที่ผูกไว้ วิธี Markdown ในรีโปใช้ได้กับเครื่องใดที่อ่านไฟล์ได้ การเปิดปลั๊กอินในแชตและเข้าถึง vault จริงเป็นคนละขั้นตอน เริ่มด้วย template ก่อนเพื่อให้ทบทวนได้จากมือถือโดยไม่ต้องเปิดบริการเพิ่ม
