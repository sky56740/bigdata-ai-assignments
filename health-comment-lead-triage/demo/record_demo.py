# -*- coding: utf-8 -*-
"""Record the 45-60s real-operation demo with Playwright + Edge, then convert to MP4."""
from __future__ import annotations

import shutil
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "demo"))
import server  # noqa: E402

from playwright.sync_api import sync_playwright  # noqa: E402
import imageio_ffmpeg  # noqa: E402

OUT_DIR = ROOT / "portfolio"
SHOT_DIR = OUT_DIR / "demo_screenshots"
RAW_DIR = ROOT / "demo" / "_raw"
OUT_MP4 = OUT_DIR / "实机演示短片_50s.mp4"

TEXT1 = "我按视频里的方法每天敲胆经，两周后睡眠好多了，但早上口苦，还要继续吗？"
TEXT2 = "贴多久比较好？"


def move(page, x, y, steps=18, pause=16):
    """Move the mouse smoothly so the recorded cursor is easy to follow."""
    pos = getattr(move, "_pos", (640, 360))
    x0, y0 = pos
    for i in range(1, steps + 1):
        t = i / steps
        page.mouse.move(x0 + (x - x0) * t, y0 + (y - y0) * t)
        page.wait_for_timeout(pause)
    move._pos = (x, y)


def center(page, selector):
    box = page.locator(selector).bounding_box()
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def record():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    video_dir = RAW_DIR / "video"
    if video_dir.exists():
        shutil.rmtree(video_dir)
    video_dir.mkdir(parents=True)

    srv = server.make_server(0)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{port}/"

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        ctx = browser.new_context(
            viewport={"width": 1280, "height": 720},
            record_video_dir=str(video_dir),
            record_video_size={"width": 1280, "height": 720},
            device_scale_factor=1,
            locale="zh-CN",
        )
        page = ctx.new_page()
        page.goto(url, wait_until="networkidle")
        page.wait_for_timeout(700)
        page.evaluate("setCaption('① 输入一条模型没见过的新评论，不修改任何参数')")
        page.wait_for_timeout(4000)

        # ---- first input: type a genuinely new comment
        tx, ty = center(page, "#text")
        move(page, tx, ty, 16, 14)
        page.mouse.click(tx, ty)
        page.wait_for_timeout(250)
        page.locator("#text").press_sequentially(TEXT1, delay=34)
        page.wait_for_timeout(450)

        bx, by = center(page, "#run")
        move(page, bx - 40, by, 14, 14)
        page.wait_for_timeout(250)
        page.evaluate("setCaption('② 点击「开始初筛」：看实时输出结论、判断依据与人工复核提示')")
        page.wait_for_timeout(500)
        page.mouse.click(bx, by)
        page.wait_for_timeout(1000)

        # hover reasons / risk / decision so the viewer can read along
        page.evaluate("setCaption('③ 实时结果：P=0.705 ≥ 0.44 → 值得跟进；依据来自问号、篇幅等主要特征')")
        move(page, 900, 305, 20, 18)
        page.wait_for_timeout(4200)
        move(page, 880, 405, 16, 18)
        page.evaluate("setCaption('④ 同时提示人工复核风险：含「口苦」不适描述，须编辑确认后才能跟进')")
        page.wait_for_timeout(4600)
        move(page, 900, 478, 14, 18)
        page.wait_for_timeout(3800)

        # ---- second input: short boundary case
        c2x, c2y = center(page, "#chip2")
        move(page, c2x, c2y, 22, 16)
        page.wait_for_timeout(300)
        page.mouse.click(c2x, c2y)
        page.wait_for_timeout(550)
        move(page, bx, by, 14, 14)
        page.wait_for_timeout(300)
        page.evaluate("setCaption('⑤ 换一条边界短句「贴多久比较好？」：P=0.042 < 0.44，模型判信息不足')")
        page.mouse.click(bx, by)
        page.wait_for_timeout(1100)
        move(page, 900, 305, 18, 18)
        page.wait_for_timeout(3400)

        page.evaluate("setCaption('⑥ 但短评论漏报率 57.9%：风险提示强制人工复核，不得直接关闭——这是模型盲区')")
        move(page, 880, 405, 18, 18)
        page.wait_for_timeout(5400)
        move(page, 900, 478, 14, 18)
        page.wait_for_timeout(3800)

        # ---- endcard
        page.evaluate("setCaption('⑦ 结论：机器只做前置排序，编辑拍板；仅限小范围试用，不自动回复、不自动转客服')")
        page.evaluate("showEndcard()")
        page.wait_for_timeout(9000)

        video = page.video
        ctx.close()
        browser.close()
        raw_path = Path(video.path())
    srv.shutdown()
    return raw_path


def convert(raw_path: Path):
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    tmp = OUT_DIR / "_demo_tmp.mp4"
    cmd = [
        ffmpeg, "-y", "-i", str(raw_path),
        "-c:v", "libx264", "-preset", "medium", "-crf", "24",
        "-pix_fmt", "yuv420p", "-r", "25", "-movflags", "+faststart",
        "-an", str(tmp),
    ]
    import subprocess
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    if r.returncode != 0:
        print(r.stderr[-2000:])
        raise SystemExit("ffmpeg failed")
    if OUT_MP4.exists():
        OUT_MP4.unlink()
    tmp.replace(OUT_MP4)
    print("wrote", OUT_MP4, OUT_MP4.stat().st_size, "bytes")


def screenshots():
    """Clean stills for the zip / report (separate from the recording)."""
    srv = server.make_server(0)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1, locale="zh-CN")
        page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
        page.wait_for_timeout(300)
        page.evaluate("setCaption('① 输入一条模型没见过的新评论，不修改任何参数')")
        page.click("#chip1")
        page.wait_for_timeout(150)
        page.evaluate("setCaption('② 点击「开始初筛」：看实时输出结论、判断依据与人工复核提示')")
        page.click("#run")
        page.wait_for_timeout(900)
        page.mouse.move(1000, 430)
        page.wait_for_timeout(200)
        page.screenshot(path=str(SHOT_DIR / "01_新评论_值得跟进与风险提示.png"))
        page.click("#chip2")
        page.wait_for_timeout(150)
        page.evaluate("setCaption('⑤ 换一条边界短句「贴多久比较好？」：P=0.042 < 0.44，模型判信息不足')")
        page.click("#run")
        page.wait_for_timeout(900)
        page.mouse.move(1000, 460)
        page.wait_for_timeout(200)
        page.screenshot(path=str(SHOT_DIR / "02_短句边界_强制人工复核.png"))
        page.evaluate("setCaption('⑦ 结论：机器只做前置排序，编辑拍板；仅限小范围试用，不自动回复、不自动转客服')")
        page.evaluate("showEndcard()")
        page.wait_for_timeout(500)
        page.screenshot(path=str(SHOT_DIR / "03_结论_人机分工.png"))
        browser.close()
    srv.shutdown()


def duration(path: Path):
    import cv2
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    n = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    cap.release()
    return n / fps if fps else 0


if __name__ == "__main__":
    if "--shots-only" in sys.argv:
        screenshots()
    else:
        raw = record()
        print("raw:", raw, raw.stat().st_size)
        convert(raw)
        screenshots()
        print("duration:", round(duration(OUT_MP4), 2), "s")
