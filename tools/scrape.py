#!/usr/bin/env python3

import argparse
import datetime
import hashlib
import json
import random
import time
import urllib.parse
import uuid
from pathlib import Path

import requests

UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
MIXIN_KEY_ENC_TAB = [
    46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35,
    27, 43, 5, 49, 33, 9, 42, 19, 29, 28, 14, 39, 12, 38, 41, 13,
    37, 48, 7, 16, 24, 55, 40, 61, 26, 17, 0, 1, 60, 51, 30, 4,
    22, 25, 54, 21, 56, 59, 6, 63, 57, 62, 11, 36, 20, 34, 44, 52,
]


class BilibiliClient:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": UA,
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Referer": "https://www.bilibili.com/",
            "Origin": "https://www.bilibili.com",
        })
        self.mixin_key = None
        self._bootstrap()

    def _set_cookie(self, name, value):
        self.session.cookies.set(name, value, domain=".bilibili.com")

    def _bootstrap(self):
        try:
            self.session.get("https://www.bilibili.com/", timeout=15)
        except requests.RequestException:
            pass

        try:
            spi = self.session.get(
                "https://api.bilibili.com/x/frontend/finger/spi", timeout=15
            ).json()["data"]
        except Exception:
            spi = {"b_3": str(uuid.uuid4()).upper() + "infoc", "b_4": str(uuid.uuid4())}

        self._set_cookie("buvid3", spi["b_3"])
        self._set_cookie("buvid4", spi["b_4"])
        self._set_cookie("b_nut", str(int(time.time())))
        self._set_cookie(
            "b_lsid",
            hex(int(time.time()))[2:].upper()
            + "".join(random.choices("0123456789ABCDEF", k=8)),
        )
        self._set_cookie("_uuid", str(uuid.uuid4()).upper() + "infoc")
        self._set_cookie(
            "buvid_fp",
            hashlib.md5(self.session.cookies.get("buvid3", "").encode()).hexdigest(),
        )
        self._refresh_wbi_keys()

    def _refresh_wbi_keys(self):
        try:
            data = self.session.get(
                "https://api.bilibili.com/x/web-interface/nav", timeout=15
            ).json().get("data", {})
            if not data.get("wbi_img"):
                raise ValueError("missing wbi_img")
            img = data["wbi_img"]["img_url"].rsplit("/", 1)[-1].split(".")[0]
            sub = data["wbi_img"]["sub_url"].rsplit("/", 1)[-1].split(".")[0]
            raw = img + sub
            self.mixin_key = "".join(raw[i] for i in MIXIN_KEY_ENC_TAB if i < len(raw))[:32]
        except Exception:
            self.mixin_key = "ea1db124af3c7062474693fa704f4ff8"

    @staticmethod
    def _filter_value(value):
        return "".join(c for c in str(value) if c not in "!'()*")

    def sign(self, params):
        params = {k: self._filter_value(v) for k, v in params.items()}
        params["wts"] = int(time.time())
        query = urllib.parse.urlencode(sorted(params.items()))
        params["w_rid"] = hashlib.md5((query + self.mixin_key).encode()).hexdigest()
        return params

    def get_json(self, url, params=None, referer=None, wbi=False, retries=5):
        headers = {"Referer": referer} if referer else {}
        last_err = None
        for attempt in range(retries):
            try:
                p = self.sign(params or {}) if wbi else (params or {})
                resp = self.session.get(url, params=p, headers=headers, timeout=15)
                payload = resp.json()
                if resp.status_code == 200 and payload.get("code") == 0:
                    return payload
                last_err = f"HTTP {resp.status_code}: {payload.get('code')} {payload.get('message')}"
            except Exception as exc:
                last_err = repr(exc)
            wait = 1.5 * (attempt + 1) + random.random()
            time.sleep(wait)
            if attempt % 2 == 0:
                self._bootstrap()
            else:
                self._refresh_wbi_keys()
        raise RuntimeError(f"请求失败 {url}: {last_err}")


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="抓取 B 站全站排行榜与每周必看")
    parser.add_argument("--out", default="data", help="输出目录（默认 ./data）")
    args = parser.parse_args()

    out = Path(args.out)
    client = BilibiliClient()
    today = datetime.date.today().isoformat()

    ranking = client.get_json(
        "https://api.bilibili.com/x/web-interface/ranking/v2",
        params={"rid": 0, "type": "all", "web_location": "333.934"},
        referer="https://www.bilibili.com/v/popular/rank/all",
        wbi=True,
    )
    ranking_path = out / "ranking" / f"{today}.json"
    write_json(ranking_path, ranking)
    print(f"全站排行榜: {len(ranking['data']['list'])} 条 -> {ranking_path}")

    series_list = client.get_json(
        "https://api.bilibili.com/x/web-interface/popular/series/list",
        referer="https://www.bilibili.com/v/popular/weekly",
    )
    weeks = series_list["data"]["list"]
    weekly_path = out / "weekly" / "weekly.json"
    write_json(weekly_path, series_list)
    print(f"每周必看列表: {len(weeks)} 期 -> {weekly_path}")

    latest_number = weeks[0]["number"] if weeks else 404
    latest = client.get_json(
        "https://api.bilibili.com/x/web-interface/popular/series/one",
        params={"number": latest_number},
        referer="https://www.bilibili.com/v/popular/weekly",
    )
    detail_path = out / "weekly" / f"{latest_number}.json"
    write_json(detail_path, latest)
    print(
        f"每周必看最新期(第{latest_number}期): "
        f"{len(latest['data']['list'])} 条 -> {detail_path}"
    )


if __name__ == "__main__":
    main()
