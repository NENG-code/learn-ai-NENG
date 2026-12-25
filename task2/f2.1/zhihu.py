import csv
import json
import subprocess
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

DIR = Path(__file__).parent
COOKIE = DIR / "cookies.json"
OUT = DIR / "zhihu_机器学习_回答.csv"
QIDS = ("19766160 427355674 365148040 26006703 477863997 657302311 "
        "60241622 266291909 20757000 63883507 37871406 20691338 "
        "26726794 465290543 51039416 20962240 21090429 363503176 "
        "58992444 267280961").split()


def clean(s):
    return "\n".join(x.strip() for x in s.replace("\u200b", "").splitlines() if x.strip())


with sync_playwright() as p:
    # 默认 launch 会被知乎返回 40362，所以正常启动浏览器再连接
    proc = subprocess.Popen([
        p.chromium.executable_path, "--remote-debugging-port=9222",
        f"--user-data-dir={DIR / 'browser_data'}", "--no-first-run", "about:blank",
    ])
    time.sleep(3)
    browser = p.chromium.connect_over_cdp("http://127.0.0.1:9222")
    page = browser.contexts[0].pages[0]

    if COOKIE.exists():
        page.context.add_cookies(json.loads(COOKIE.read_text(encoding="utf-8"))["cookies"])

    page.goto("https://www.zhihu.com/", wait_until="domcontentloaded")
    if "/signin" in page.url or "/unhuman" in page.url:
        print("请在浏览器里扫码登录并完成验证，脚本会自动继续……")
    while "/signin" in page.url or "/unhuman" in page.url:
        time.sleep(2)
    time.sleep(2)
    page.context.storage_state(path=str(COOKIE))

    page.goto("https://www.zhihu.com/topic/19559450/top-answers")
    time.sleep(2)
    rows = []
    for qid in QIDS:
        page.goto(f"https://www.zhihu.com/question/{qid}", wait_until="domcontentloaded")
        time.sleep(2)

        title = clean(page.locator(".QuestionHeader-title").first.inner_text())
        more = page.locator("button.QuestionRichText-more")
        if more.count():
            more.first.click()
            time.sleep(0.5)
        desc = page.locator(".QuestionRichText .RichText")
        detail = clean(desc.first.inner_text()) if desc.count() else ""

        for _ in range(5):
            if page.locator(".AnswerItem").count() >= 10:
                break
            page.keyboard.press("Home")
            time.sleep(0.4)
            page.keyboard.press("End")
            time.sleep(2.5)

        answers = page.locator(".AnswerItem .RichContent .RichText").all_inner_texts()[:10]
        if len(answers) < 10:
            raise RuntimeError("回答不足 10 条：" + qid)

        rows += [[title, detail, clean(a)] for a in answers]
        print(len(rows), title)
        time.sleep(2)

    with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["问题名", "问题具体内容", "回答信息"])
        writer.writerows(rows)

    page.context.storage_state(path=str(COOKIE))
    browser.close()
    proc.terminate()
