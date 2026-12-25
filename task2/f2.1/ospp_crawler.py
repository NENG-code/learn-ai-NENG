

import csv
import html
import json
import re
from pathlib import Path

import requests

base = "https://summer.ospp.ac.cn"
output = Path("output")
pdf_dir = output / "pdfs"
pdf_dir.mkdir(parents=True, exist_ok=True)


def to_text(raw):
    raw = re.sub(r"<br\s*/?>|</p>|</div>|</li>|</h[1-6]>", "\n", raw)
    raw = re.sub(r"<[^>]+>", "", raw)
    return html.unescape(raw).strip()


# 1. 项目列表：一次请求拿回全部项目
payload = {
    "supportLanguage": [], "techTag": [], "programmingLanguageTag": [],
    "programName": "", "difficulty": [], "completionTime": [],
    "pageNum": 1, "pageSize": 200, "programType": 1, "lang": "zh", "orgName": [],
}
rows = requests.post(base + "/api/getProList", json=payload).json()["rows"]

result = []
for p in rows:
    # 2. 项目详情
    detail = requests.post(
        base + "/api/getProDetail",
        json={"programId": p["programCode"], "type": "org"},
    ).json()

    # 3. 下载申请书 PDF
    pdf_name = f"{p['programCode']}_{p['matchedStudentName']}_项目申请书.pdf"
    pdf = requests.post(
        base + "/api/publicApplication", json={"proId": str(p["proId"])}
    )
    (pdf_dir / pdf_name).write_bytes(pdf.content)

    # 整理技术领域标签
    tags = [tag for category, tag in json.loads(detail["techTag"])]

    # 整理项目产出要求
    requirements = []
    for item in detail["outputRequirement"]:
        if item:
            requirements.append(item["title"])
            requirements += ["  " + child for child in item["children"]]

    result.append({
        "项目名称": detail["programName"],
        "项目难度": detail["difficulty"],
        "技术领域标签": "、".join(tags),
        "项目简述": to_text(detail["programDesc"]),
        "项目产出要求": "\n".join(requirements),
        "申请书PDF": "pdfs/" + pdf_name,
    })

# 4. 保存为 JSON 和 CSV
(output / "projects.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
)
with (output / "projects.csv").open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(result[0].keys()))
    writer.writeheader()
    writer.writerows(result)

print("完成：", len(result), "个项目")
