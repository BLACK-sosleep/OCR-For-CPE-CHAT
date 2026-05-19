# OCR For CPE CHAT

Batch OCR สำหรับไฟล์ PDF โดยพยายามดึง `text layer` ก่อน และ fallback ไปใช้ Typhoon OCR เมื่อ PDF เป็นสแกนหรือดึงข้อความตรง ๆ ไม่ได้

## โครงสร้างโปรเจ็กต์

```text
OCR For CPE CHAT/
|- announcements/
|- curriculum/
|- regulations/
|- ocr_txt/
|- scripts/
|  \- typhoon_ocr_pdfs_to_txt.py
|- .env
|- requirements.txt
\- README.md
```

## ความสามารถหลัก

- สแกนหาไฟล์ `.pdf` แบบ recursive ภายใต้โฟลเดอร์ที่กำหนด
- ถ้า PDF มี text layer ที่ใช้งานได้ จะดึงข้อความด้วย `pypdf`
- ถ้าไม่มี text layer หรือคุณภาพไม่พอ จะส่งไฟล์ไป OCR ผ่าน Typhoon API
- เก็บผลลัพธ์เป็นไฟล์ `.txt` โดยคงโครงสร้าง path เดิมไว้ใต้ `ocr_txt/`
- รองรับ `dry-run`, `overwrite`, เลือกหน้า OCR และ debug การโหลด `.env`

## Requirements

- Python 3.10+ แนะนำ
- Typhoon API key เฉพาะกรณีที่ต้อง OCR

ติดตั้ง dependencies:

```powershell
pip install -r requirements.txt
```

## การตั้งค่า API Key

สร้างไฟล์ `.env` ที่ root ของโปรเจ็กต์:

```env
TYPHOON_API_KEY=your_api_key_here
```

สคริปต์จะอ่านค่าจากลำดับนี้:

`--api-key` -> `TYPHOON_API_KEY` -> `api_key` -> `API_KEY`

## วิธีใช้งาน

รันจาก root ของโปรเจ็กต์:

```powershell
python scripts/typhoon_ocr_pdfs_to_txt.py
```

คำสั่งนี้จะ:

- สแกนหา `.pdf` ใต้โฟลเดอร์ปัจจุบัน
- เขียนผลลัพธ์ไปที่ `ocr_txt/`
- ข้ามไฟล์ที่มี output อยู่แล้ว

### ตัวอย่างที่ใช้บ่อย

ทดสอบก่อนโดยไม่เขียนไฟล์:

```powershell
python scripts/typhoon_ocr_pdfs_to_txt.py --dry-run
```

เขียนทับไฟล์ `.txt` เดิม:

```powershell
python scripts/typhoon_ocr_pdfs_to_txt.py --overwrite
```

บังคับใช้ OCR ทุกไฟล์:

```powershell
python scripts/typhoon_ocr_pdfs_to_txt.py --force-ocr
```

OCR เฉพาะบางหน้า:

```powershell
python scripts/typhoon_ocr_pdfs_to_txt.py --force-ocr --pages "1-5,9"
```

ส่งทุกหน้าไป OCR API แบบ explicit:

```powershell
python scripts/typhoon_ocr_pdfs_to_txt.py --auto-pages
```

สแกนจาก root อื่น หรือเปลี่ยน output directory:

```powershell
python scripts/typhoon_ocr_pdfs_to_txt.py --root . --out-dir ocr_txt
```

เปิด debug สำหรับตรวจว่า `.env` ถูกอ่านหรือไม่:

```powershell
python scripts/typhoon_ocr_pdfs_to_txt.py --debug-env
```

## Arguments สำคัญ

- `--root` โฟลเดอร์ต้นทางสำหรับสแกน PDF
- `--out-dir` โฟลเดอร์ปลายทางของไฟล์ `.txt`
- `--overwrite` เขียนทับไฟล์ output เดิม
- `--dry-run` แสดงผลว่าจะทำอะไรโดยไม่เขียนไฟล์
- `--probe-pages` จำนวนหน้าที่ใช้ประเมินว่ามี text layer เพียงพอหรือไม่
- `--force-ocr` ข้ามขั้น text-layer แล้ว OCR ทันที
- `--pages` ระบุหน้าที่จะ OCR เช่น `"1-5,9"`
- `--auto-pages` สร้างรายการทุกหน้าแล้วส่งให้ OCR API
- `--api-key` ระบุ API key ผ่าน command
- `--model` ค่า default คือ `typhoon-ocr`
- `--timeout` timeout ต่อ request
- `--retries` จำนวน retry เมื่อ API ตอบกลับชั่วคราวผิดพลาด

## รูปแบบ Output

ถ้ามีไฟล์:

```text
announcements/วิชา LNG 2562.pdf
```

ผลลัพธ์จะถูกเขียนเป็น:

```text
ocr_txt/announcements/วิชา LNG 2562.txt
```

## หมายเหตุ

- ถ้าไฟล์มี text layer ที่ดีอยู่แล้ว จะไม่เรียก OCR API
- ถ้าไม่มี API key และไฟล์นั้นจำเป็นต้อง OCR สคริปต์จะรายงาน error สำหรับไฟล์นั้น
- โฟลเดอร์ `ocr_txt/` และไฟล์ `.env` ถูก ignore ใน git แล้ว
