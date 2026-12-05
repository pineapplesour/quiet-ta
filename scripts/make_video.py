"""데모 영상 만들기: 나레이션 TTS → 장면 길이 맞춘 demo.html → 헤드리스 브라우저 화면 녹화 → 음성 합치기.

  ~/miniconda3/bin/python3 scripts/make_video.py var/<기본 실행> var/<총무 프로필 실행>
필요: edge-tts, playwright(+chromium headless shell), ffmpeg. 결과: docs/demo/quiet-ta-demo.mp4
"""
import asyncio
import glob
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "demo"
TMP = Path("/tmp/quiet-ta-video")
VOICE = "ko-KR-SunHiNeural"
PAD = 0.9


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).decode())


async def tts(text, path):
    import edge_tts
    await edge_tts.Communicate(text, VOICE, rate="+8%").save(str(path))


def main(base, club):
    TMP.mkdir(exist_ok=True)
    sys.path.insert(0, str(ROOT / "scripts"))
    import make_demo
    narr = [s[4] for s in make_demo.SCENES]
    durs = {}
    for i, t in enumerate(narr):
        p = TMP / f"n{i:02d}.mp3"
        key = TMP / f"n{i:02d}.txt"  # 나레이션 문장이 바뀌면 다시 합성(예전 음성 재사용 방지)
        if not p.exists() or os.environ.get("RETTS") or not key.exists() or key.read_text(encoding="utf-8") != t:
            asyncio.run(tts(t, p))
            key.write_text(t, encoding="utf-8")
        durs[str(i)] = round(dur(p) + PAD, 2)
    total = sum(durs.values())
    print("장면 길이", durs, "합계", round(total, 1), "초")
    (TMP / "durs.json").write_text(json.dumps(durs))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "demo.html").write_text(make_demo.build(Path(base), Path(club), durs), encoding="utf-8")

    # 화면: 프레임마다 시각을 지정해 캡처(녹화 타이밍 어긋남 방지)
    from playwright.sync_api import sync_playwright
    exe = sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell")))[-1]
    fdir = TMP / "frames"
    if fdir.exists():
        for f in fdir.glob("*.jpg"):
            f.unlink()
    fdir.mkdir(exist_ok=True)
    fps = 12
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=exe)
        pg = b.new_page(viewport={"width": 1280, "height": 720})
        pg.goto((OUT / "demo.html").as_uri() + "?wait#manual")
        pg.wait_for_timeout(1000)
        n = int(total * fps)
        for i in range(n):
            pg.evaluate(f"window.__renderAt({i / fps})")
            pg.screenshot(path=str(fdir / f"f{i:05d}.jpg"), type="jpeg", quality=92)
        b.close()
    lead = 0.0
    # 음성: 장면 시작 시각에 맞춰 배치
    inputs, filt = [], []
    t = 0.0
    for i in range(len(narr)):
        inputs += ["-i", str(TMP / f"n{i:02d}.mp3")]
        ms = int((lead + t) * 1000)
        filt.append(f"[{i + 1}:a]adelay={ms}|{ms}[a{i}]")
        t += durs[str(i)]
    filt.append("".join(f"[a{i}]" for i in range(len(narr))) + f"amix=inputs={len(narr)}:normalize=0[aout]")
    out = OUT / "quiet-ta-demo.mp4"
    cmd = ["ffmpeg", "-y", "-framerate", str(fps), "-i", str(fdir / "f%05d.jpg")] + inputs + ["-filter_complex", ";".join(filt), "-map", "0:v", "-map", "[aout]",
           "-t", f"{total:.2f}", "-r", "30", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium",
           "-c:a", "aac", "-b:a", "160k", str(out)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(out, round(dur(out), 1), "초")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
