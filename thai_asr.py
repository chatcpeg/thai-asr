# -*- coding: utf-8 -*-
r"""thai_asr - this PC's standard speech-to-text (Thai first). OpenThai2.1 ASR Offline (iApp) on faster-whisper, CPU.

    ThaiASR.bat clip.mp4 [more files or folders]           -> <name>_ถอดเสียง.txt beside each file
    python thai_asr.py clip.mp4 --format txt,srt,json      -> also subtitles and word times
    python thai_asr.py clip.mp4 --stdout                   -> text on stdout only (for AI / pipes), nothing written
    import thai_asr; r = thai_asr.transcribe("clip.mp4")   -> dict (see transcribe())

Install: install.bat (or pip install -r requirements.txt, then python setup_model.py) - see README.md.
Method (measured, see README.md): audio is cut at pauses into pieces of 28 s or less and each piece is decoded without
VAD and without timestamp tokens, no_repeat_ngram_size 16. Word times come from the model's alignment heads.
Exit codes: 0 all done · 1 some files failed · 2 bad arguments / nothing to do · 3 model or packages missing
"""
import argparse, io, json, os, re, sys, time

__version__ = "1.1.0"
HERE = os.path.dirname(os.path.abspath(__file__))
# the author's PC keeps code in D:\AntigravityRepo (Google Drive sync, code only) and big files under ...\output
_DEV_REPO = os.path.normcase(r"D:\AntigravityRepo")
REPO = _DEV_REPO if os.path.normcase(HERE).startswith(_DEV_REPO + os.sep) else None
OUT_ROOT = os.environ.get("THAI_ASR_OUT") or r"D:\Comfy-Desktop\ComfyUI-Shared\output\thai-asr"
_DEV_MODEL = r"D:\Comfy-Desktop\ComfyUI-Shared\output\openthai-asr\ct2_model"


def _model_dir():
    """THAI_ASR_MODEL_DIR, else ./model (setup_model.py puts it there), else the author's PC path"""
    for d in (os.environ.get("THAI_ASR_MODEL_DIR"), os.path.join(HERE, "model"), _DEV_MODEL):
        if d and os.path.isfile(os.path.join(d, "model.bin")):
            return d
    return os.environ.get("THAI_ASR_MODEL_DIR") or os.path.join(HERE, "model")


OPENTHAI_DIR = _model_dir()
SR = 16000
MAX_PIECE_S = 28.0
LINE_GAP_S = 0.5                       # a pause this long starts a new line in the .txt
SRT_MAX_S, SRT_MAX_CHARS = 6.0, 42     # one subtitle cue at most this long
MEDIA = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".wma", ".amr", ".mp4", ".mkv", ".mov", ".avi",
         ".webm", ".m4v", ".wmv", ".flv", ".3gp", ".ts", ".mts", ".mpg", ".mpeg"}
SUFFIX = "_ถอดเสียง"

os.environ.setdefault("HF_HUB_OFFLINE", "1")             # never wait on the internet (a check once hung a job for days)


def err(msg):
    print(msg, file=sys.stderr, flush=True)


# ------------------------------------------------------------------ audio


def split_at_pauses(x, max_s=MAX_PIECE_S, pause_s=0.25):
    """Cut points (samples) so every piece is at most max_s long, in the middle of the longest pause in the last 40%
    of the allowed window (its quietest 0.2 s if it has no pause). Same method as iApp's transcribe.py for OpenThai2.1.
    Copies: tools/whisper-share/app/transcribe.py, tools/voice-check/voice_check.py - keep them the same."""
    import numpy as np
    min_s = max_s * 0.6
    hop, win = int(0.01 * SR), int(0.025 * SR)
    n = max(1 + (len(x) - win) // hop, 1)
    frames = np.lib.stride_tricks.sliding_window_view(x, win)[::hop][:n] if len(x) >= win else x[None, :]
    db = 20 * np.log10(np.sqrt((frames.astype(np.float64) ** 2).mean(1) + 1e-12) + 1e-9)
    quiet = db < max(np.percentile(db, 10) + 8.0, np.percentile(db, 95) - 35.0)
    cuts, t0 = [], 0
    while (n - t0) * 0.01 > max_s:
        lo, hi = t0 + int(min_s * 100), t0 + int(max_s * 100)
        best, best_len, run = None, 0, 0
        for i in range(lo, hi):
            if quiet[i]:
                run += 1
                if run > best_len:
                    best_len, best = run, i - run // 2
            else:
                run = 0
        if best is None or best_len < int(pause_s * 100):
            sm = np.convolve(db[lo:hi], np.ones(20) / 20, mode="valid")
            best = lo + int(sm.argmin()) + 10
        cuts.append(best * hop)
        t0 = best
    return cuts


def collapse_loops(t, min_repeats=5, keep=2):
    """a word or short phrase repeated 5+ times in a row (a decoding loop) is cut back to 2 copies"""
    return re.sub(r"(.{1,20}?)\1{%d,}" % (min_repeats - 1), lambda m: m.group(1) * keep, t)


def decode(path):
    """media -> 16 kHz mono float32. PyAV first, ffmpeg (temp wav, deleted) if PyAV cannot read it."""
    from faster_whisper import decode_audio
    try:
        return decode_audio(path, sampling_rate=SR)
    except Exception as e:  # noqa: BLE001
        import shutil, subprocess, tempfile, wave
        import numpy as np
        if not shutil.which("ffmpeg"):
            raise RuntimeError("อ่านไฟล์เสียงไม่ได้ (%s) และไม่พบ ffmpeg" % e)
        tmp = tempfile.mkdtemp(prefix="thai_asr_")
        try:
            wav = os.path.join(tmp, "a.wav")
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vn", "-ac", "1", "-ar", str(SR), wav],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode or not os.path.isfile(wav):
                raise RuntimeError("อ่านไฟล์เสียงไม่ได้: %s" % (r.stderr.strip()[-300:] or e))
            with wave.open(wav) as w:
                return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768.0
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------ model


_MODELS = {}


def load_model(name="openthai", threads=None):
    """'openthai' (default) | a faster-whisper name (large-v3-turbo ...) | a converted model folder. Cached."""
    from faster_whisper import WhisperModel
    threads = threads or max(4, min(16, (os.cpu_count() or 8) // 2))
    key = (name, threads)
    if key not in _MODELS:
        path = OPENTHAI_DIR if name == "openthai" else name
        if name == "openthai" and not os.path.isfile(os.path.join(OPENTHAI_DIR, "model.bin")):
            raise FileNotFoundError("ไม่พบโมเดล OpenThai ที่ %s - ติดตั้งด้วย install.bat หรือ "
                                    "python setup_model.py (ดู README.md)" % OPENTHAI_DIR)
        kw = dict(device="cpu", compute_type="int8", cpu_threads=threads)
        try:
            _MODELS[key] = WhisperModel(path, local_files_only=not os.path.isdir(path), **kw)
        except Exception:  # noqa: BLE001 - a hub name not cached yet: download once
            if os.path.isdir(path):
                raise
            err("ไม่พบโมเดล %s ในเครื่อง - กำลังดาวน์โหลด (ครั้งเดียว)..." % name)
            _MODELS[key] = WhisperModel(path, **kw)
    return _MODELS[key]


# ------------------------------------------------------------------ transcribe


def transcribe(path, lang="th", model="openthai", threads=None, progress=None):
    """media file -> {"media", "duration", "model", "language", "seconds",
                      "segments": [{"start", "end", "text", "words": [{"start", "end", "word", "prob"}]}],
                      "lines": [{"start", "end", "text"}], "text"}
    segments = one per decoded piece (<= 28 s, cut at pauses); lines = the same text split at pauses of 0.5 s+.
    Times in seconds of the whole file. lang=None lets the model detect it (OpenThai is trained for Thai)."""
    t_start = time.time()
    m = load_model(model, threads) if isinstance(model, str) else model
    x = decode(path)
    dur = len(x) / float(SR)
    cuts = [0] + (split_at_pauses(x) if dur > MAX_PIECE_S else []) + [len(x)]
    pieces = [(a, b) for a, b in zip(cuts, cuts[1:]) if b - a > SR // 10]
    extra = {"no_repeat_ngram_size": 16} if model == "openthai" else {}
    segments, seen = [], None
    for k, (a, b) in enumerate(pieces):
        off = a / float(SR)
        segs, info = m.transcribe(x[a:b], language=lang, beam_size=5, vad_filter=False, without_timestamps=True,
                                  condition_on_previous_text=False, word_timestamps=True, **extra)
        seen = seen or info.language
        # only the first segment: without timestamp tokens it already covers the whole piece. word_timestamps makes
        # faster-whisper seek to the last word's end and decode the leftover tail again, and that second pass made
        # up words ("อืม อืม อือฮึ", "ค่ะ สวัสดี" squeezed into the last 0.3 s) - stopping also saves the time.
        for s in segs:
            text = collapse_loops(s.text.strip())
            if text:
                toks = [(w.word, w.start + off, w.end + off, w.probability) for w in (s.words or [])]
                words = merge_words(toks)
                segments.append({"start": words[0]["start"] if words else round(s.start + off, 2),
                                 "end": words[-1]["end"] if words else round(s.end + off, 2), "text": text,
                                 "words": words})
            break
        if progress:
            progress(k + 1, len(pieces), b / float(SR), dur)
    mark_pauses(segments, x)
    lines = split_lines(segments)
    return {"media": os.path.abspath(path), "duration": round(dur, 2), "model": model if isinstance(model, str) else "?",
            "language": seen or lang, "seconds": round(time.time() - t_start, 1), "segments": segments, "lines": lines,
            "text": "\n".join(l["text"] for l in lines)}


# ------------------------------------------------------------------ words, pauses, lines
# The model's "words" are byte-pair pieces - for Thai mostly single letters or marks (ใ / คร / ว / ่ / า) - and their
# times touch end to end: a pause is folded into the next piece (measured: ข 2.42-3.44 s after a 1 s pause; no gap
# between pieces at all in 5.5 min). So pieces are merged into dictionary words (tools/thai-reading's segmenter, else
# whole letter clusters) and pauses are found in the audio itself.

_THAI_RUN = re.compile("[ก-๎]+|\\S+")
_SEG = []


def _segmenter():
    """thai_read maximal-matching word segmenter (dictionary of tools/thai-reading), or None"""
    if not _SEG:
        try:
            import tempfile
            sys.path.insert(0, os.environ.get("THAI_READING_DIR") or os.path.join(os.path.dirname(HERE), "thai-reading"))
            import thai_read
            my = os.path.join(tempfile.gettempdir(), "thai_asr_no_my_readings.txt")       # never created
            _SEG.append(thai_read.Reader(style="dict", my_file=my).segment)
        except Exception:  # noqa: BLE001 - clusters are good enough for line breaks
            _SEG.append(None)
    return _SEG[0]


def _clusters(run):
    """a Thai run -> letter clusters: a cut only before a consonant or a leading vowel, never after a leading vowel
    (so no tone mark or vowel ends up on its own)"""
    out, cur = [], ""
    for ch in run:
        if cur and ("ก" <= ch <= "ฮ" or ch in "เแโใไ") and cur[-1] not in "เแโใไ":
            out.append(cur)
            cur = ""
        cur += ch
    return out + ([cur] if cur else [])


def merge_words(toks):
    """[(piece, start, end, prob)] -> [{"start", "end", "word", "prob", "space"}]: real words with times. space = the
    model wrote a space before the word."""
    chars = []                                              # (char, start, end, prob) for every letter
    for piece, st, en, p in toks:
        chars += [(c, st, en, p) for c in piece]
    full = "".join(c[0] for c in chars)
    seg = _segmenter()
    out = []
    for m in _THAI_RUN.finditer(full):
        run, i = m.group(), m.start()
        if "ก" <= run[0] <= "๎":
            parts = [t for t, _ in seg(run)] if seg else _clusters(run)
        else:
            parts = [run]
        for part in parts:
            cs = chars[i:i + len(part)]
            out.append({"start": round(cs[0][1], 2), "end": round(cs[-1][2], 2), "word": part,
                        "prob": round(sum(c[3] for c in cs) / len(cs), 3),
                        "space": i == m.start() and i > 0 and full[i - 1].isspace()})
            i += len(part)
    return out


def quiet_frames(x):
    """10 ms frames -> True where quiet (the same test split_at_pauses uses)"""
    import numpy as np
    hop, win = int(0.01 * SR), int(0.025 * SR)
    n = max(1 + (len(x) - win) // hop, 1)
    frames = np.lib.stride_tricks.sliding_window_view(x, win)[::hop][:n] if len(x) >= win else x[None, :]
    db = 20 * np.log10(np.sqrt((frames.astype(np.float64) ** 2).mean(1) + 1e-12) + 1e-9)
    return db < max(np.percentile(db, 10) + 8.0, np.percentile(db, 95) - 35.0)


def mark_pauses(segments, x, gap=LINE_GAP_S):
    """word["pause"] = True when the speaker stops for gap s+ right before it. The longest quiet run inside a word's
    time span is the pause folded into it: in its first half -> before this word, else -> before the next one."""
    q = quiet_frames(x)
    for s in segments:
        ws = s["words"]
        for w in ws:
            w["pause"] = False
        for k, w in enumerate(ws):
            a, b = int(w["start"] * 100), int(w["end"] * 100)
            best, run, q0 = 0, 0, a
            for f in range(a, min(b, len(q))):
                run = run + 1 if q[f] else 0
                if run > best:
                    best, q0 = run, f - run + 1
            if best >= gap * 100:
                q1 = q0 + best                                  # the quiet run is frames q0 .. q1-1
                if (q0 + q1) / 2.0 < (a + b) / 2.0:             # before the word: it starts when the quiet ends
                    w["start"] = round(min(q1 / 100.0, w["end"]), 2)
                    w["pause"] = k > 0
                else:                                           # after it: it ends when the quiet starts
                    w["end"] = round(max(q0 / 100.0, w["start"]), 2)
                    if k + 1 < len(ws):
                        ws[k + 1]["pause"] = True
        if ws:
            s["start"], s["end"] = ws[0]["start"], ws[-1]["end"]


def _join(ws):
    return "".join((" " if w["space"] and i else "") + w["word"] for i, w in enumerate(ws)).strip()


def split_lines(segments):
    """segments -> lines broken where the speaker pauses (the model writes Thai with almost no spaces, so a 28 s piece
    is one long run of text otherwise). A segment without word times stays one line."""
    out = []
    for s in segments:
        ws = s["words"]
        if not ws:
            out.append({"start": s["start"], "end": s["end"], "text": s["text"]})
            continue
        cur = [ws[0]]
        for w in ws[1:]:
            if w.get("pause"):
                out.append({"start": cur[0]["start"], "end": cur[-1]["end"], "text": _join(cur)})
                cur = []
            cur.append(w)
        out.append({"start": cur[0]["start"], "end": cur[-1]["end"], "text": _join(cur)})
    return [l for l in out if l["text"]]


def to_srt(segments):
    """subtitle cues: a new cue at every pause, and before a word that would make it longer than SRT_MAX_S seconds or
    SRT_MAX_CHARS letters (always between whole words)"""
    cues = []
    for s in segments:
        ws = s["words"] or [{"start": s["start"], "end": s["end"], "word": s["text"], "space": False}]
        cur = []
        for w in ws:
            if cur and (w.get("pause") or w["end"] - cur[0]["start"] > SRT_MAX_S or
                        len(_join(cur + [w])) > SRT_MAX_CHARS):
                cues.append(cur)
                cur = []
            cur.append(w)
        if cur:
            cues.append(cur)

    def ts(t):
        ms = int(round(max(t, 0) * 1000))
        h, ms = divmod(ms, 3600000)
        mi, ms = divmod(ms, 60000)
        se, ms = divmod(ms, 1000)
        return "%02d:%02d:%02d,%03d" % (h, mi, se, ms)

    out = []
    for i, c in enumerate(cues, 1):
        out.append("%d\n%s --> %s\n%s\n" % (i, ts(c[0]["start"]), ts(c[-1]["end"]),
                                            _join(c)))
    return "\n".join(out)


def clock(t):
    t = int(t)
    h, r = divmod(t, 3600)
    return "%d:%02d:%02d" % (h, r // 60, r % 60) if h else "%02d:%02d" % (r // 60, r % 60)


def to_txt(r, times):
    return "\n".join(("[%s] " % clock(l["start"]) if times else "") + l["text"] for l in r["lines"]) + "\n"


# ------------------------------------------------------------------ files


def out_base(src, out_dir):
    r"""where <name>_ถอดเสียง.* goes: --out-dir, else beside the source - except on the author's PC, where a source
    inside D:\AntigravityRepo (code only, Google Drive sync) writes to the same relative path under OUT_ROOT"""
    stem = os.path.splitext(os.path.basename(src))[0] + SUFFIX
    if out_dir:
        return os.path.join(out_dir, stem)
    d = os.path.dirname(os.path.abspath(src))
    if REPO and (os.path.normcase(d) == REPO or os.path.normcase(d).startswith(REPO + os.sep)):
        d = os.path.join(OUT_ROOT, os.path.relpath(d, REPO))
    return os.path.join(d, stem)


def expand(items, recursive):
    files = []
    for it in items:
        it = it.strip().strip('"')
        if os.path.isdir(it):
            walk = os.walk(it) if recursive else [(it, [], os.listdir(it))]
            for d, _, names in walk:
                files += [os.path.join(d, n) for n in sorted(names)
                          if os.path.splitext(n)[1].lower() in MEDIA and SUFFIX not in n]
        else:
            files.append(it)
    return files


def ask_for_files():
    """double-clicked .bat with no files: let the user drag files into the window"""
    err("ลากไฟล์เสียง/วิดีโอ (หรือโฟลเดอร์) มาวางในหน้าต่างนี้ แล้วกด Enter  ·  กด Enter เฉย ๆ = ปิด")
    try:
        line = input("> ").strip()
    except EOFError:
        return []
    files, cur, quoted = [], "", False
    for ch in line:                                         # Explorer puts paths with spaces in "..."
        if ch == '"':
            quoted = not quoted
        elif ch == " " and not quoted:
            if cur:
                files.append(cur)
            cur = ""
        else:
            cur += ch
    return files + ([cur] if cur else [])


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", help="audio/video files or folders")
    ap.add_argument("--format", default=os.environ.get("THAI_ASR_FORMAT") or "txt",
                    help="comma list of txt, srt, json (default txt)")
    ap.add_argument("--times", action="store_true", default=os.environ.get("THAI_ASR_TIMES") == "1",
                    help="[mm:ss] before every line of the .txt")
    ap.add_argument("--out-dir", help="write the outputs here instead of beside each file")
    ap.add_argument("--stdout", action="store_true", help="print the text (or JSON with --format json) to stdout, "
                                                          "write no files")
    ap.add_argument("--lang", default=os.environ.get("THAI_ASR_LANG") or "th",
                    help="speech language (default th; 'auto' = detect; OpenThai is trained for Thai and English)")
    ap.add_argument("--model", default=os.environ.get("THAI_ASR_MODEL") or "openthai",
                    help="openthai (default) | large-v3-turbo (other languages) | a converted model folder")
    ap.add_argument("--recursive", action="store_true", help="also look in sub-folders of a folder")
    ap.add_argument("--skip-done", action="store_true", help="skip files whose output already exists")
    ap.add_argument("--threads", type=int, help="CPU threads (default half the cores, 4-16)")
    ap.add_argument("--version", action="version", version=__version__)
    a = ap.parse_args(argv)
    fmts = [f.strip().lower() for f in a.format.split(",") if f.strip()]
    if not fmts or any(f not in ("txt", "srt", "json") for f in fmts):
        err("--format รับได้แค่ txt, srt, json (คั่นด้วยจุลภาค)")
        return 2
    items = a.files or ([] if a.stdout or not sys.stdin.isatty() else ask_for_files())
    files = expand(items, a.recursive)
    if not files:
        err("ไม่มีไฟล์ให้ถอดเสียง  ·  วิธีใช้: python thai_asr.py <ไฟล์หรือโฟลเดอร์> [--format txt,srt,json]")
        return 2
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        err("Python ตัวนี้ไม่มี faster-whisper (%s)\n  ติดตั้ง: install.bat หรือ pip install -r requirements.txt "
            "(ดู README.md)" % sys.executable)
        return 3
    lang = None if a.lang == "auto" else a.lang
    try:
        err("กำลังโหลดโมเดล %s ..." % a.model)
        load_model(a.model, a.threads)
    except Exception as e:  # noqa: BLE001
        err("โหลดโมเดลไม่ได้: %s" % e)
        return 3
    failed = 0
    for i, src in enumerate(files, 1):
        err("[%d/%d] %s" % (i, len(files), src))
        if not os.path.isfile(src):
            err("  ไม่พบไฟล์")
            failed += 1
            continue
        base = out_base(src, a.out_dir)
        if a.skip_done and not a.stdout and all(os.path.isfile(base + "." + f) for f in fmts):
            err("  มีผลอยู่แล้ว ข้าม")
            continue

        def prog(k, n, t, dur):
            if sys.stderr.isatty():
                print("\r  ถอดไปแล้ว %3d%%  (%s / %s)" % (int(t / dur * 100) if dur else 100, clock(t), clock(dur)),
                      end="", file=sys.stderr, flush=True)
        try:
            r = transcribe(src, lang, a.model, a.threads, prog)      # the model loaded above is cached
        except Exception as e:  # noqa: BLE001
            err("\n  ถอดเสียงไม่ได้: %s: %s" % (type(e).__name__, e))
            failed += 1
            continue
        if sys.stderr.isatty():
            err("")
        err("  ยาว %s · ใช้เวลา %.0f วินาที" % (clock(r["duration"]), r["seconds"]))
        if a.stdout:
            print(json.dumps(r, ensure_ascii=False, indent=1) if fmts == ["json"] else to_txt(r, a.times), end="")
            continue
        os.makedirs(os.path.dirname(base), exist_ok=True)
        body = {"txt": lambda: to_txt(r, a.times), "srt": lambda: to_srt(r["segments"]),
                "json": lambda: json.dumps(r, ensure_ascii=False, indent=1)}
        for f in fmts:
            p = base + "." + f
            with io.open(p, "w", encoding="utf-8-sig" if f != "json" else "utf-8", newline="\r\n" if f != "json"
                         else "\n") as fh:
                fh.write(body[f]())
            err("  -> %s" % p)
    if failed:
        err("ไม่สำเร็จ %d ไฟล์" % failed)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
