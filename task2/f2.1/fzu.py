

import csv
import os
import time
import re
from urllib.parse import urljoin, urlparse, parse_qs

import requests
from bs4 import BeautifulSoup


# ==================== 基本配置 ====================

START_URL = "https://jwch.fzu.edu.cn/jxtz.htm"
BASE_URL = "https://jwch.fzu.edu.cn/"
MAX_NOTICES = 500

CSV_FILE = "fzu_notices.csv"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
}

COLUMNS = [
    "通知标题", "发布时间", "通知人/来源", "通知链接",
    "通知正文", "附件名称", "附件链接", "附件下载次数"
]


# ==================== 获取通知列表 ====================

def get_notice_list(session):
    """自动翻页，获取最多500条通知。"""

    notice_list = []
    page_url = START_URL

    while page_url and len(notice_list) < MAX_NOTICES:

        print("正在读取列表页：", page_url)

        response = session.get(page_url, timeout=20)
        response.raise_for_status()
        response.encoding = response.apparent_encoding

        soup = BeautifulSoup(response.text, "html.parser")

        items = soup.select("ul.list-gl li")

        if not items:
            print("没有找到通知列表，停止翻页。")
            break

        for item in items:

            link = item.find("a", href=True)

            if link is None:
                continue

            title = link.get_text(strip=True)
            detail_url = urljoin(page_url, link["href"])

            date_tag = item.select_one("span.doclist_time")
            date = date_tag.get_text(strip=True) if date_tag else ""

            # 从列表条目中提取通知来源
            # 例如：【综合科】、【教学运行】
            item_text = item.get_text(" ", strip=True)

            match = re.search(r"【([^】]+)】", item_text)

            publisher = match.group(1).strip() if match else ""

            # 检查通知链接是否重复
            exists = False

            for old_notice in notice_list:
                if old_notice["通知链接"] == detail_url:
                    exists = True
                    break

            if title and not exists:

                notice_list.append({
                    "通知标题": title,
                    "发布时间": date,
                    "通知链接": detail_url,
                    "通知人/来源": publisher
                })

                if not publisher:
                    print("提醒：没有提取到通知来源：", title)

            if len(notice_list) >= MAX_NOTICES:
                break

        # 查找下一页
        next_page = ""

        for link in soup.find_all("a", href=True):

            if link.get_text(strip=True) == "下页":
                next_page = urljoin(page_url, link["href"])
                break

        page_url = next_page

        time.sleep(0.5)

    return notice_list


# ==================== 提取通知正文 ====================

def get_notice_content(soup):
    """提取通知正文纯文字。"""

    content_box = soup.select_one("div.v_news_content")

    if content_box is None:
        return ""

    for tag in content_box.find_all(["script", "style"]):
        tag.decompose()

    return content_box.get_text("\n", strip=True)


# ==================== 提取附件 ====================

def get_attachments(session, soup, detail_url):
    """提取附件名称、链接和下载次数。"""

    names = []
    urls = []
    counts = []

    for link in soup.select('a[href*="download.jsp"]'):

        file_url = urljoin(detail_url, link["href"])

        if file_url in urls:
            continue

        file_name = (
            link.get_text(strip=True)
            or file_url.split("/")[-1]
        )

        query = parse_qs(urlparse(file_url).query)

        file_id = query.get("wbfileid", [""])[0]
        owner = query.get("owner", [""])[0]

        download_count = ""

        if file_id and owner:

            count_url = urljoin(
                BASE_URL,
                "system/resource/code/news/click/clicktimes.jsp"
            )

            params = {
                "wbnewsid": file_id,
                "owner": owner,
                "type": "wbnewsfile",
                "randomid": "nattach"
            }

            try:

                result = session.get(
                    count_url,
                    params=params,
                    headers={"Referer": detail_url},
                    timeout=15
                )

                result.raise_for_status()

                data = result.json()

                if isinstance(data, list) and data:
                    data = data[0]

                if isinstance(data, dict):

                    download_count = data.get(
                        "wbshowtimes",
                        data.get("clicktime", "")
                    )

            except (requests.RequestException, ValueError):
                download_count = ""

        names.append(file_name)
        urls.append(file_url)
        counts.append(str(download_count))

    return (
        " | ".join(names),
        " | ".join(urls),
        " | ".join(counts)
    )


# ==================== 获取通知详情 ====================

def get_notice_detail(session, notice):
    """进入通知详情页，提取正文和附件。"""

    response = session.get(
        notice["通知链接"],
        timeout=20
    )

    response.raise_for_status()
    response.encoding = response.apparent_encoding

    soup = BeautifulSoup(response.text, "html.parser")

    # 提取通知正文
    content = get_notice_content(soup)

    # 来源已经在列表页提取，这里直接使用
    publisher = notice.get("通知人/来源", "")

    # 提取附件
    attachment_names, attachment_urls, download_counts = get_attachments(
        session,
        soup,
        notice["通知链接"]
    )

    return {
        "通知标题": notice["通知标题"],
        "发布时间": notice.get("发布时间", ""),
        "通知人/来源": publisher,
        "通知链接": notice["通知链接"],
        "通知正文": content,
        "附件名称": attachment_names,
        "附件链接": attachment_urls,
        "附件下载次数": download_counts
    }


# ==================== 保存CSV ====================

def save_to_csv(row):
    """每完成一条通知就保存一次。"""

    file_exists = os.path.exists(CSV_FILE)

    with open(
        CSV_FILE,
        "a",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=COLUMNS
        )

        if not file_exists or os.path.getsize(CSV_FILE) == 0:
            writer.writeheader()

        writer.writerow(row)


# ==================== 主程序 ====================

def main():

    session = requests.Session()
    session.headers.update(HEADERS)

    # 获取通知列表
    notice_list = get_notice_list(session)

    # 续跑保护：已经在 CSV 里的通知链接不再重复抓取、重复追加
    done_urls = set()
    if os.path.exists(CSV_FILE) and os.path.getsize(CSV_FILE) > 0:
        with open(CSV_FILE, "r", encoding="utf-8-sig", newline="") as file:
            for old_row in csv.DictReader(file):
                link = (old_row.get("通知链接") or "").strip()
                if link:
                    done_urls.add(link)

    notice_list = [n for n in notice_list if n["通知链接"] not in done_urls]

    print("\n找到通知数量：", len(notice_list))
    print("CSV 中已有通知：", len(done_urls), "，本次待抓取：", len(notice_list))

    if not notice_list:
        print("没有获取到通知，请检查网络或网页结构。")
        return

    # 统计来源提取情况
    publisher_success = sum(
        1 for notice in notice_list
        if notice.get("通知人/来源")
    )

    print("成功提取来源数量：", publisher_success)
    print("来源缺失数量：", len(notice_list) - publisher_success)

    success = 0
    failed = 0

    # 逐条获取通知详情
    for number, notice in enumerate(notice_list, start=1):

        print(
            "\n正在处理第",
            number,
            "条：",
            notice["通知标题"]
        )

        print("通知来源：", notice["通知人/来源"])

        try:

            detail = get_notice_detail(session, notice)
            print("终端检查：", notice.get("通知人/来源"))
            print("写入前检查：", detail.get("通知人/来源"))
            save_to_csv(detail)

            success += 1

            print(
                "完成，正文长度：",
                len(detail["通知正文"])
            )

        except requests.RequestException as error:

            failed += 1

            print("这条通知获取失败：", error)

        time.sleep(0.5)

    print("\n========== 任务结束 ==========")

    print("列表获取数量：", len(notice_list))
    print("来源提取成功数量：", publisher_success)
    print("详情成功数量：", success)
    print("详情失败数量：", failed)
    print("结果文件：", CSV_FILE)


if __name__ == "__main__":
    main()
