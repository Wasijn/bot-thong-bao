"""
Theo dõi trang thông báo của trường, có thông báo mới thì gửi tin nhắn Telegram.

Cài thư viện:   pip install requests beautifulsoup4
Chạy liên tục:  python theo_doi_thong_bao.py
Chạy 1 lần:     python theo_doi_thong_bao.py --once   (dùng với cron / Task Scheduler / GitHub Actions)

Lần chạy đầu tiên chỉ ghi nhớ các thông báo hiện có, không gửi tin (tránh bị spam).
"""
import json
import os
import sys
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

# ====== CẤU HÌNH: sửa 4 dòng này ======
URL = os.getenv("TRANG_THONG_BAO") or "https://example.edu.vn/thong-bao"  # địa chỉ trang thông báo
CSS_SELECTOR = os.getenv("CSS_SELECTOR") or "a"  # nên thu hẹp, ví dụ ".news-list a"
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN") or "DAN_TOKEN_VAO_DAY"
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID") or "DAN_CHAT_ID_VAO_DAY"
# =======================================

INTERVAL = 600  # kiểm tra mỗi 10 phút
SEEN_FILE = Path(__file__).with_name("da_thay.json")
HEADERS = {"User-Agent": "Mozilla/5.0 (theo-doi-thong-bao)"}


def lay_thong_bao():
    resp = requests.get(URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    ket_qua = {}
    for a in soup.select(CSS_SELECTOR):
        tieu_de = a.get_text(" ", strip=True)
        href = a.get("href")
        if href and len(tieu_de) >= 10:  # bỏ các link ngắn như "Trang chủ"
            ket_qua[urljoin(URL, href)] = tieu_de
    return ket_qua


def gui_telegram(noi_dung):
    r = requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
        data={"chat_id": CHAT_ID, "text": noi_dung},
        timeout=30,
    )
    r.raise_for_status()


def kiem_tra():
    hien_tai = lay_thong_bao()
    da_thay = set(json.loads(SEEN_FILE.read_text("utf-8"))) if SEEN_FILE.exists() else None

    if da_thay is None:  # lần đầu: chỉ ghi nhớ
        SEEN_FILE.write_text(json.dumps(list(hien_tai)), "utf-8")
        print(f"Đã ghi nhớ {len(hien_tai)} thông báo hiện có.")
        return

    moi = {u: t for u, t in hien_tai.items() if u not in da_thay}
    for url, tieu_de in moi.items():
        gui_telegram(f"Thông báo mới:\n{tieu_de}\n{url}")
        print("Đã gửi:", tieu_de)
    if moi:
        SEEN_FILE.write_text(json.dumps(list(da_thay | set(moi))), "utf-8")
    else:
        print("Chưa có thông báo mới.")


if __name__ == "__main__":
    if "--once" in sys.argv:
        kiem_tra()
    else:
        while True:
            try:
                kiem_tra()
            except Exception as e:  # mạng lỗi thì thử lại lần sau
                print("Lỗi:", e)
            time.sleep(INTERVAL)
