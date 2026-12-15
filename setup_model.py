# -*- coding: utf-8 -*-
"""setup_model - download OpenThai2.1 ASR Offline (iApp) from Hugging Face and convert it for faster-whisper.

    python setup_model.py                       -> ./model  (about 1.6 GB; the 3.2 GB download is deleted afterwards)
    python setup_model.py --out D:\\models\\openthai   then set THAI_ASR_MODEL_DIR to that folder
    python setup_model.py --from <folder>       convert a copy you already downloaded (no internet)

Needs the packages in requirements-model.txt (torch CPU + transformers) for the conversion only; thai_asr.py itself
does not use them. The model is under the OpenThai Community License 1.1 - its LICENSE and NOTICE are copied next to
the converted model.
"""
import argparse, json, os, shutil, sys

REPO_ID = "iapp/OpenThai2.1-ASR-Offline-20261212"
HERE = os.path.dirname(os.path.abspath(__file__))


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=os.path.join(HERE, "model"), help="where the converted model goes (./model)")
    ap.add_argument("--from", dest="src", help="an already downloaded Hugging Face copy of the model")
    ap.add_argument("--keep-download", action="store_true", help="keep the 3.2 GB Hugging Face copy")
    a = ap.parse_args(argv)
    out = os.path.abspath(a.out)
    if os.path.isfile(os.path.join(out, "model.bin")):
        print("มีโมเดลอยู่แล้ว: %s (ลบโฟลเดอร์นี้ก่อนถ้าจะสร้างใหม่)" % out)
        return 0
    try:
        from ctranslate2.converters import TransformersConverter
        import transformers, torch  # noqa: F401  - the converter needs both
    except ImportError as e:
        print("ขาด package สำหรับแปลงโมเดล (%s)\n  ติดตั้ง: pip install -r requirements-model.txt" % e, file=sys.stderr)
        return 3

    src, downloaded = a.src, False
    if not src:
        from huggingface_hub import snapshot_download
        src = out + "_download"
        print("ดาวน์โหลด %s (~3.2 GB) -> %s" % (REPO_ID, src), flush=True)
        snapshot_download(REPO_ID, local_dir=src)
        downloaded = True
    if not os.path.isfile(os.path.join(src, "config.json")):
        print("ไม่ใช่โฟลเดอร์โมเดล Hugging Face: %s" % src, file=sys.stderr)
        return 2

    print("แปลงเป็น CTranslate2 (float16) -> %s ... (ใช้เวลาไม่กี่นาที)" % out, flush=True)
    tmp = out + "_tmp"
    TransformersConverter(src, copy_files=["tokenizer.json", "preprocessor_config.json"]).convert(
        tmp, quantization="float16", force=True)
    for f in ("LICENSE", "NOTICE"):
        if os.path.isfile(os.path.join(src, f)):
            shutil.copy2(os.path.join(src, f), os.path.join(tmp, f))
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.replace(tmp, out)

    with open(os.path.join(out, "config.json"), encoding="utf-8") as fh:
        heads = len(json.load(fh).get("alignment_heads") or [])
    if not heads:
        print("คำเตือน: โมเดลที่แปลงได้ไม่มี alignment_heads - เวลาของคำ/การขึ้นบรรทัดจะคลาด", file=sys.stderr)
    if downloaded and not a.keep_download:
        shutil.rmtree(src, ignore_errors=True)
    print("เสร็จ: %s (alignment heads %d)" % (out, heads))
    if os.path.normcase(out) != os.path.normcase(os.path.join(HERE, "model")):
        print("ตั้งตัวแปร THAI_ASR_MODEL_DIR=%s ให้ thai_asr.py หาโมเดลเจอ" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
