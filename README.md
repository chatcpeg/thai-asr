# ThaiASR — ถอดเสียงพูดภาษาไทยเป็นข้อความ บนเครื่องตัวเอง

ลากไฟล์เสียงหรือวิดีโอมาวาง ได้ไฟล์ข้อความ (`.txt`) ซับไตเติล (`.srt`) หรือ `.json` ที่มีเวลาของทุกคำ

- ใช้โมเดล **OpenThai2.1 ASR Offline** ของ iApp (อันดับ 1 บน Thai ASR Leaderboard ในกลุ่มโมเดลที่รันในเครื่องได้)
  ผ่าน [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
- **รันบน CPU** ไม่ต้องมีการ์ดจอ · **ไม่ส่งไฟล์ออกไปไหน** (ต่อเน็ตแค่ตอนติดตั้ง)
- ผิดน้อยกว่า Whisper large-v3-turbo แบบปกติ 3–10 เท่ากับเสียงไทย (ผลวัดอยู่หัวข้อ "ทำไมแม่นกว่า")
- ขึ้นบรรทัดใหม่ตรงที่ผู้พูดหยุด ไม่ใช่ข้อความยาวติดกันทั้งไฟล์
- ใช้ได้ 3 แบบ: **ลากไฟล์ใส่ `.bat`** (Windows) · **คำสั่ง CLI** · **`import` ใน Python**

| ไฟล์ | คืออะไร |
|---|---|
| `ThaiASR.bat` | ลากไฟล์มาวางเพื่อถอดเสียง (Windows) |
| `thai_asr.py` | ตัวโปรแกรม ใช้เป็น CLI หรือ import ก็ได้ |
| `install.bat` | ติดตั้งทุกอย่างในคลิกเดียว (Windows) |
| `setup_model.py` | ดาวน์โหลดโมเดลแล้วแปลงให้ faster-whisper ใช้ได้ |
| `requirements.txt` | package ที่ใช้ตอนถอดเสียง |
| `requirements-model.txt` | package เพิ่มเติมที่ใช้แค่ตอนแปลงโมเดลครั้งแรก (torch CPU + transformers) |

โมเดล (1.6 GB) ไม่ได้อยู่ใน repo นี้ เพราะใหญ่เกินกว่าที่ GitHub รับได้ ตอนติดตั้งจะดาวน์โหลดจาก Hugging Face ให้เอง

---

## ติดตั้ง

ต้องมี **Python 3.10–3.12** ([python.org](https://www.python.org/downloads/)) · พื้นที่ว่าง ~6 GB ระหว่างติดตั้ง (เหลือ ~3 GB หลังเสร็จ)
· ใช้เวลา 10–30 นาทีตามความเร็วเน็ต

### Windows — คลิกเดียว
1. ดาวน์โหลด repo (ปุ่ม **Code → Download ZIP** แล้วแตกไฟล์ หรือ `git clone`)
2. ดับเบิลคลิก **`install.bat`** แล้วรอจนขึ้น `Done.`

สคริปต์จะสร้าง `.venv\` (Python + package) และ `model\` (โมเดล) ไว้ในโฟลเดอร์เดียวกัน ย้ายทั้งโฟลเดอร์ไปที่อื่นได้

### ทำเอง / Linux / macOS / สำหรับ AI
```bash
git clone https://github.com/chatcpeg/thai-asr.git
cd thai-asr
python -m venv .venv
# Windows: .venv\Scripts\activate      Linux/macOS: source .venv/bin/activate
pip install -r requirements-model.txt   # = requirements.txt + torch CPU + transformers
python setup_model.py                   # ดาวน์โหลด ~3.2 GB แล้วแปลงเป็น ./model (~1.6 GB)
pip uninstall -y torch transformers     # (ไม่บังคับ) คืนพื้นที่ ~1 GB หลังแปลงเสร็จ
```
- ใช้แค่ `requirements.txt` ได้ถ้ามีโมเดลที่แปลงแล้วอยู่ก่อน (ชี้ด้วย `THAI_ASR_MODEL_DIR`)
- **ต้องใช้ `av==18.1.0`** — av 19 ใช้กับ faster-whisper 1.2.1 ไม่ได้ (pin ไว้ใน requirements แล้ว)
- ถ้าโหลดโมเดลจาก Hugging Face ไว้แล้ว: `python setup_model.py --from <โฟลเดอร์>` · เก็บโมเดลที่อื่น: `--out <โฟลเดอร์>`
  แล้วตั้ง `THAI_ASR_MODEL_DIR` ชี้ไปที่นั่น
- ไฟล์ที่ PyAV อ่านไม่ได้ สคริปต์จะลองใช้ `ffmpeg` (ถ้ามีใน PATH)

---

## วิธีใช้ — สำหรับคน

### ลากไฟล์ (Windows)
1. **ลากไฟล์เสียงหรือวิดีโอ** (หลายไฟล์ หรือทั้งโฟลเดอร์ก็ได้) **มาวางบน `ThaiASR.bat`**
2. รอจนหน้าต่างขึ้น `-> ...txt` แล้วกดปุ่มใดก็ได้เพื่อปิด
3. ได้ **`<ชื่อเดิม>_ถอดเสียง.txt`** อยู่ข้างไฟล์ต้นฉบับ

ดับเบิลคลิก `ThaiASR.bat` เฉย ๆ ก็ได้ หน้าต่างจะให้ลากไฟล์มาวางแล้วกด Enter

**ใส่ในเมนูคลิกขวา → Send to** (ทำครั้งเดียว) — เปิด PowerShell ในโฟลเดอร์นี้แล้ววาง:
```powershell
$s = (New-Object -ComObject WScript.Shell).CreateShortcut("$env:APPDATA\Microsoft\Windows\SendTo\ถอดเสียง (ThaiASR).lnk"); $s.TargetPath = (Resolve-Path .\ThaiASR.bat).Path; $s.Save()
```
จากนั้นคลิกขวาไฟล์ → Show more options → Send to → **ถอดเสียง (ThaiASR)**

### ตัวเลือก (ใส่ต่อท้ายคำสั่ง)
```powershell
.\ThaiASR.bat "D:\คลิป\สัมภาษณ์.mp4" --times --format txt,srt
```
| ตัวเลือก | ได้อะไร |
|---|---|
| `--times` | ใส่เวลา `[นาที:วินาที]` หน้าทุกบรรทัด |
| `--format txt,srt` | ได้ซับไตเติล `.srt` ด้วย (ใส่ในโปรแกรมตัดต่อ / YouTube ได้) |
| `--format txt,srt,json` | ได้ `.json` ที่มีเวลาของทุกคำด้วย |
| `--out-dir D:\ผลถอดเสียง` | เก็บผลไว้ในโฟลเดอร์เดียว แทนข้างไฟล์ต้นฉบับ |
| `--recursive` | ใส่โฟลเดอร์แล้วหาในโฟลเดอร์ย่อยด้วย |
| `--skip-done` | ข้ามไฟล์ที่ถอดไว้แล้ว |
| `--lang en` | เสียงภาษาอังกฤษล้วน (`--lang auto` = ให้โมเดลเดาเอง) |
| `--model large-v3-turbo` | **ภาษาอื่นที่ไม่ใช่ไทย/อังกฤษ** (จีน ญี่ปุ่น เกาหลี ...) — ดาวน์โหลด Whisper ให้เองครั้งแรก |
| `--threads 8` | จำนวน CPU thread (ค่าเริ่มต้น ครึ่งหนึ่งของคอร์ 4–16) |

ตั้งค่าถาวรด้วยตัวแปรสภาพแวดล้อม (มีผลกับการลากไฟล์ด้วย): `THAI_ASR_TIMES=1` · `THAI_ASR_FORMAT=txt,srt`
· `THAI_ASR_LANG` · `THAI_ASR_MODEL` · `THAI_ASR_MODEL_DIR` · `THAI_ASR_PY` (python.exe ที่ `.bat` ใช้)
· `THAI_ASR_NOPAUSE=1` (ไม่ต้องรอกดปุ่มตอนจบ)

### ผลที่ได้
```
[00:00] เพื่อนบางคนตอนเรามีปัญหาหายเงียบเลย
[00:04] โทรไปก็ไม่รับทักไปก็อ่านไม่ตอบ
```
- ขึ้นบรรทัดใหม่เมื่อผู้พูดหยุดเกินครึ่งวินาที (บางจุดคลาดไปหนึ่งคำ ข้อความยังครบ)
- โมเดลนี้เขียนไทย**แทบไม่เว้นวรรค** · คำภาษาอังกฤษในประโยคไทยเขียนเป็นตัวอังกฤษ
- ไม่แยกว่าใครพูด

---

## วิธีใช้ — สำหรับ AI / สคริปต์

ใช้ Python ของ `.venv` (หรือ venv ที่ติดตั้ง `requirements.txt` แล้ว)

### CLI
```bash
PY=.venv/Scripts/python.exe        # Linux/macOS: .venv/bin/python
$PY thai_asr.py clip.mp4 --stdout                      # ข้อความออก stdout อย่างเดียว ไม่เขียนไฟล์ (ความคืบหน้าออก stderr)
$PY thai_asr.py clip.mp4 --stdout --format json        # JSON เต็ม (มีเวลาทุกคำ) ออก stdout
$PY thai_asr.py clip.mp4 --format txt,srt,json --out-dir out/
$PY thai_asr.py folder/ --recursive --skip-done --format json --out-dir out/
```
- stdout เป็น UTF-8 เสมอ — ตัวที่รับต่อ (pipe / subprocess) ต้องอ่านเป็น UTF-8
- **exit code:** `0` สำเร็จทุกไฟล์ · `1` บางไฟล์ไม่สำเร็จ · `2` argument ผิด / ไม่มีไฟล์ · `3` ไม่มีโมเดลหรือ package
- ไฟล์ยาวใช้เวลา ~25 วินาทีต่อเสียง 1 นาที — ควรรันแบบ background

### Python
```python
import sys; sys.path.insert(0, "path/to/thai-asr")
import thai_asr
r = thai_asr.transcribe("clip.mp4")                    # lang="th", model="openthai" เป็นค่าเริ่มต้น
r["text"]                                              # ข้อความทั้งหมด ขึ้นบรรทัดตามช่วงหยุดพูด
for line in r["lines"]: line["start"], line["end"], line["text"]
for seg in r["segments"]:                              # ท่อนละไม่เกิน 28 วิ (ตัดตรงช่วงเงียบ)
    for w in seg["words"]: w["start"], w["end"], w["word"], w["prob"]
thai_asr.to_srt(r["segments"])                         # สตริง .srt
```
โมเดลโหลดครั้งเดียวแล้ว cache ไว้ เรียกหลายไฟล์ต่อกันได้เร็ว · ถ้าโค้ดของคุณรันใน venv อื่น ให้เรียกผ่าน
`subprocess` + `--stdout --format json` แทน import

### โครงสร้าง JSON
```json
{"media": "D:\\...\\clip.mp4", "duration": 23.58, "model": "openthai", "language": "th", "seconds": 21.4,
 "segments": [{"start": 0.12, "end": 23.4, "text": "เพื่อนบางคน...",
               "words": [{"start": 0.0, "end": 0.46, "word": "เพื่อน", "prob": 0.97, "space": false, "pause": false},
                         {"start": 2.06, "end": 2.38, "word": "เรา", "prob": 0.95, "space": false, "pause": true}]}],
 "lines": [{"start": 0.0, "end": 1.25, "text": "เพื่อนบางคนตอน"}],
 "text": "เพื่อนบางคนตอน\nเรามีปัญหาหายเงียบเลย\n..."}
```
- เวลาเป็นวินาทีของทั้งไฟล์ · เวลาคำคลาดได้ราว ±0.2 วิ
- `space` = โมเดลเว้นวรรคก่อนคำนี้ · `pause` = ผู้พูดหยุด ≥ 0.5 วิ ก่อนคำนี้ (วัดจากระดับเสียงจริง)
- `words` ตัดคำด้วยพจนานุกรมของ [thai-reading](https://github.com/chatcpeg/thai-reading) ถ้ามีอยู่ข้าง ๆ
  (`../thai-reading` หรือตั้ง `THAI_READING_DIR`) — ไม่มีก็ใช้ได้ จะตัดเป็นกลุ่มตัวอักษรแทน

---

## ทำไมแม่นกว่า (วัดจริง 2026-12-14)

ทดสอบกับคลิป 15 คลิปที่มีบทพูดต้นฉบับ วัด **อัตราตัวอักษรผิด (CER)** หลังตัดช่องว่าง/เครื่องหมาย — ยิ่งน้อยยิ่งดี

| วิธี | ทีละคลิป | ไฟล์ยาว 5.5 นาที |
|---|---:|---:|
| Whisper large-v3-turbo แบบปกติ (VAD + timestamp) | 6.36% | **24.05%** (ข้ามเสียงพูดไปทั้งท่อน) |
| Whisper large-v3-turbo หั่นตามช่วงหยุด | – | 11.20% |
| OpenThai ผ่าน transformers ของ iApp (ต้นฉบับ) | 2.51% | 2.51% |
| **OpenThai บน faster-whisper + หั่นตามช่วงหยุด (ตัวนี้)** | **1.99%** | **2.38%** |

- โมเดลแปลงเป็น CTranslate2 แล้วรันแบบ int8 บน CPU ผลเท่าต้นฉบับ และตอนถอดเสียงไม่ต้องใช้ torch
- **หั่นเสียงตรงช่วงหยุด** เป็นท่อนละไม่เกิน 28 วิ แล้วถอดทีละท่อนแบบไม่ใช้ VAD และไม่ใช้ timestamp token
  (ค่าเริ่มต้นของ faster-whisper ผิด 3.03% และบางคลิปผิด 17.7% เพราะ VAD ตัดเสียงพูดทิ้ง) — วิธีหั่นลอกจาก `transcribe.py` ของ iApp
- ใช้ผลแค่ segment แรกของแต่ละท่อน: เมื่อเปิด word_timestamps faster-whisper จะถอดหางท่อนซ้ำ
  แล้วแต่งคำขึ้นมาเอง ("อืม อืม อือฮึ", "ค่ะ สวัสดี") — เจอ 14 จาก 15 คลิป

**ข้อจำกัด**
- เสียงทดสอบเป็นเสียงพูดที่สะอาด **ยังไม่ได้วัดกับเสียงที่มีเสียงรบกวนมาก / หลายคนพูดพร้อมกัน**
- คำที่ออกเสียงเพี้ยนนิดเดียว โมเดลมักถอดเป็นคำที่ถูก — ใช้ตรวจว่า "พูดถูกไหม" ได้ไม่ 100%
- OpenThai ฝึกมาสำหรับไทย/อังกฤษ ภาษาอื่นใช้ `--model large-v3-turbo`

## ความเร็ว (CPU int8 · วัดบนเครื่องผู้พัฒนา)
| เสียง | ใช้เวลา |
|---|---:|
| คลิป 20–24 วิ | ~9 วิ (รวมโหลดโมเดล ~4 วิ) |
| ไฟล์ 5 นาที 27 วิ | 132 วิ |

≈ **25 วินาทีต่อเสียง 1 นาที** — เครื่องที่ CPU น้อยกว่าหรือมีงานอื่นกิน CPU อยู่จะช้ากว่านี้

## สัญญาอนุญาต
- **โค้ดใน repo นี้:** MIT (ไฟล์ `LICENSE`)
- **โมเดล (ไม่ได้อยู่ใน repo):** OpenThai Community License 1.1 (iApp) — ใช้ส่วนตัวและธุรกิจที่รายได้รวมไม่เกิน 10 ล้านดอลลาร์ต่อปีได้ฟรี
  อ่านเงื่อนไขเต็มใน `model/LICENSE` และ `model/NOTICE` หลังติดตั้ง · ถ้าส่งโมเดลต่อต้องแนบสองไฟล์นี้และบอกว่าแก้อะไร
- **faster-whisper:** MIT

---

## สำหรับเครื่องของผู้พัฒนา (X3DPC)

> เจ้าของสั่ง 2026-12-14: ถอดเสียงพูด (ไทยเป็นหลัก) ในเครื่องนี้ให้ใช้ตัวนี้ — ทั้งคนที่ลากไฟล์เอง และ AI ที่ทำงานให้
> อย่าเขียนตัวถอดเสียงใหม่ และอย่าเรียก `WhisperModel("large-v3-turbo")` เองกับเสียงไทย

- โค้ดอยู่ที่ `D:\AntigravityRepo\tools\thai-asr\` (sync กับ Google Drive เก็บแค่โค้ด) — **ห้ามติดตั้ง `.venv` / `model` ในนี้**
- Python: `D:\Comfy-Desktop\ComfyUI-Shared\output\openthai-asr\venv\Scripts\python.exe` (`.bat` ใช้ตัวนี้เมื่อไม่มี `.venv`)
- โมเดล: `D:\Comfy-Desktop\ComfyUI-Shared\output\openthai-asr\ct2_model\` (โปรแกรมหาเองเมื่อไม่มี `./model`)
- ถ้าไฟล์ต้นฉบับอยู่ใน `D:\AntigravityRepo` และไม่ได้ใส่ `--out-dir` ผลจะไปที่
  `D:\Comfy-Desktop\ComfyUI-Shared\output\thai-asr\<path เดิม>\` (เฉพาะเมื่อโค้ดรันจาก `D:\AntigravityRepo`)
- งานเฉพาะทาง: ตรวจเสียงพากย์เทียบบท → `tools\voice-check` · ชุดพกพาส่งเพื่อน →
  `output\whisper-share\OpenThaiASR.zip` (สร้างด้วย `tools\whisper-share\build.py --openthai`)
- `split_at_pauses` มีสำเนา 3 ที่ (ที่นี่, `voice-check`, `whisper-share\app\transcribe.py`) แก้ต้องแก้ให้เหมือนกัน
