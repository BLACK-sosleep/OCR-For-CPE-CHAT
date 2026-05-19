# OCR For CPE CHAT

Batch OCR สำหรับไฟล์ PDF โดยพยายามดึง `text layer` ก่อน และ fallback ไปใช้ Typhoon OCR เมื่อ PDF เป็นสแกนหรือดึงข้อความตรง ๆ ไม่ได้

## โครงสร้างโปรเจ็กต์

```text
OCR For CPE CHAT/
|- announcements/
|- curriculum/
|- regulations/
|- ocr_txt/
|- translated_en/
|- translated_th_formal/
|- scripts/
|  \- typhoon_ocr_pdfs_to_txt.py
|  \- typhoon_translate_txt_to_en.py
|  \- typhoon_translate_txt_to_th_formal.py
|- .env
|- requirements.txt
\- README.md
```

## ความสามารถหลัก

- สแกนหาไฟล์ `.pdf` แบบ recursive ภายใต้โฟลเดอร์ที่กำหนด
- ถ้า PDF มี text layer ที่ใช้งานได้ จะดึงข้อความด้วย `pypdf`
- ถ้าไม่มี text layer หรือคุณภาพไม่พอ จะส่งไฟล์ไป OCR ผ่าน Typhoon API
- เก็บผลลัพธ์เป็นไฟล์ `.txt` โดยคงโครงสร้าง path เดิมไว้ใต้ `ocr_txt/`
- แปลไฟล์ `.txt` เป็นภาษาอังกฤษด้วย Typhoon LLM และแยก output ต่อไฟล์ใต้ `translated_en/`
- แปลไฟล์ภาษาอังกฤษเป็นภาษาไทยแบบทางการสำหรับเอกสารสารเคมี/เทคนิค และแยก output ต่อไฟล์ใต้ `translated_th_formal/`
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

### 1. OCR PDF เป็น TXT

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

### 2. แปล TXT เป็นอังกฤษแยกไฟล์

หลังจากได้ไฟล์ใน `ocr_txt/` แล้ว ให้รัน:

```powershell
python scripts/typhoon_translate_txt_to_en.py
```

คำสั่งนี้จะ:

- สแกนหาไฟล์ `.txt` ใต้ `ocr_txt/`
- แปลเป็นภาษาอังกฤษด้วย Typhoon LLM
- เขียนผลลัพธ์ไปที่ `translated_en/`
- คงโครงสร้าง path เดิมแยกตามไฟล์

ตัวอย่างที่ใช้บ่อย:

```powershell
python scripts/typhoon_translate_txt_to_en.py --dry-run
```

```powershell
python scripts/typhoon_translate_txt_to_en.py --overwrite
```

```powershell
python scripts/typhoon_translate_txt_to_en.py --root ocr_txt --out-dir translated_en
```

```powershell
python scripts/typhoon_translate_txt_to_en.py --model typhoon-v2.5-30b-a3b-instruct
```

```powershell
python scripts/typhoon_translate_txt_to_en.py --chunk-chars 8000 --max-tokens 4096
```

### 3. แปลอังกฤษเป็นไทยแบบทางการแยกไฟล์

ใช้สำหรับเอกสารสารเคมี, ความปลอดภัย, SDS, เอกสารห้องปฏิบัติการ, หรือข้อมูลเทคนิค:

```powershell
python scripts/typhoon_translate_txt_to_th_formal.py
```

คำสั่งนี้จะ:

- สแกนหาไฟล์ `.txt` ใต้ `translated_en/` ตามค่า default
- แปลจากอังกฤษเป็นไทยแบบทางการด้วย Typhoon LLM
- รักษาตัวเลข, หน่วย, CAS number, chemical name, formula, heading และ tag ให้มากที่สุด
- เขียนผลลัพธ์ไปที่ `translated_th_formal/`

ตัวอย่างที่ใช้บ่อย:

```powershell
python scripts/typhoon_translate_txt_to_th_formal.py --dry-run
```

```powershell
python scripts/typhoon_translate_txt_to_th_formal.py --overwrite
```

```powershell
python scripts/typhoon_translate_txt_to_th_formal.py --root translated_en --out-dir translated_th_formal
```

```powershell
python scripts/typhoon_translate_txt_to_th_formal.py --chunk-chars 8000 --max-tokens 4096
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

Arguments สำคัญของสคริปต์แปล:

- `--root` โฟลเดอร์ต้นทางของไฟล์ `.txt` ที่ต้องการแปล
- `--out-dir` โฟลเดอร์ปลายทางของไฟล์อังกฤษ
- `--overwrite` เขียนทับไฟล์แปลเดิม
- `--dry-run` ตรวจรายการไฟล์โดยยังไม่เรียก API
- `--model` โมเดล Typhoon LLM ที่ใช้แปล
- `--chunk-chars` ขนาด chunk โดยประมาณสำหรับไฟล์ยาว
- `--max-tokens` จำนวน output token สูงสุดต่อ chunk
- `--system-prompt` override prompt การแปล หากต้องการกำหนด style เอง

Arguments สำคัญของสคริปต์แปลอังกฤษ -> ไทยทางการ:

- `--root` โฟลเดอร์ต้นทางของไฟล์อังกฤษ `.txt`
- `--out-dir` โฟลเดอร์ปลายทางของไฟล์ภาษาไทย
- `--overwrite` เขียนทับไฟล์แปลเดิม
- `--dry-run` ตรวจรายการไฟล์โดยยังไม่เรียก API
- `--chunk-chars` ขนาด chunk โดยประมาณสำหรับไฟล์ยาว
- `--max-tokens` จำนวน output token สูงสุดต่อ chunk
- `--system-prompt` override prompt ได้ หากต้องการศัพท์เฉพาะหน่วยงาน

## รูปแบบ Output

ถ้ามีไฟล์:

```text
announcements/วิชา LNG 2562.pdf
```

ผลลัพธ์จะถูกเขียนเป็น:

```text
ocr_txt/announcements/วิชา LNG 2562.txt
```

และเมื่อแปล จะได้:

```text
translated_en/announcements/วิชา LNG 2562.txt
```

ถ้าแปลอังกฤษเป็นไทยแบบทางการต่อ จะได้:

```text
translated_th_formal/announcements/วิชา LNG 2562.txt
```

## หมายเหตุ

- ถ้าไฟล์มี text layer ที่ดีอยู่แล้ว จะไม่เรียก OCR API
- ถ้าไม่มี API key และไฟล์นั้นจำเป็นต้อง OCR สคริปต์จะรายงาน error สำหรับไฟล์นั้น
- สคริปต์แปลจะรักษาไฟล์เป็นคนละไฟล์ ไม่รวมหลายเอกสารเข้าด้วยกัน
- สคริปต์ `typhoon_translate_txt_to_th_formal.py` ตั้ง prompt ให้เหมาะกับเอกสารสารเคมี/ความปลอดภัย และพยายามรักษาศัพท์เทคนิค, สูตรเคมี, CAS number, และหน่วยวัด
- โมเดล `Typhoon Translate` มีหน้าโมเดลแยก แต่จากเอกสารที่ตรวจล่าสุดยังไม่เปิดให้ใช้ผ่าน Typhoon API ดังนั้นสคริปต์นี้ใช้ `chat/completions` กับ Typhoon LLM แทน
- โฟลเดอร์ `ocr_txt/`, `translated_en/`, `translated_th_formal/` และไฟล์ `.env` ถูก ignore ใน git แล้ว
