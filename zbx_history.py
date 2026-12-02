#!/usr/bin/env python3
from __future__ import annotations
import argparse
import datetime as dt
import json
import os
import sys
import urllib.request

SCENARIO, STEP = "lr1-app", "home"
KEYS = {
    "code": f"web.test.rspcode[{SCENARIO},{STEP}]",   # код відповіді кроку (0 - з'єднання не встановлено)
    "fail": f"web.test.fail[{SCENARIO}]",             # номер кроку, що завершився помилкою (0 - успіх)
    "error": f"web.test.error[{SCENARIO}]",           # текст останньої помилки
    "time": f"web.test.time[{SCENARIO},{STEP},resp]", # час відповіді кроку, с
}


class Api:
    def __init__(self, url: str):
        self.url, self.token, self.n = url, None, 0

    def call(self, method: str, params):
        self.n += 1
        headers = {"Content-Type": "application/json-rpc"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        body = json.dumps({"jsonrpc": "2.0", "method": method, "params": params, "id": self.n}).encode()
        with urllib.request.urlopen(urllib.request.Request(self.url, body, headers), timeout=15) as r:
            data = json.load(r)
        if "error" in data:
            sys.exit(f"{method}: {data['error']['message']} {data['error']['data']}")
        return data["result"]


def ts(value: str) -> int:
    return int(dt.datetime.strptime(value, "%Y-%m-%d %H:%M").astimezone().timestamp())


def hms(clock) -> str:
    return dt.datetime.fromtimestamp(int(clock)).strftime("%H:%M:%S")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--url", default="http://127.0.0.1:8081/api_jsonrpc.php")
    p.add_argument("--host", default="lab1-app", help="вузол Zabbix із веб-сценарієм")
    p.add_argument("--since", required=True, help='"YYYY-MM-DD HH:MM", місцевий час')
    p.add_argument("--till", required=True, help='"YYYY-MM-DD HH:MM", місцевий час')
    a = p.parse_args()

    api = Api(a.url)
    api.token = api.call("user.login", {"username": "Admin", "password": os.environ["ZBX_ADMIN_PASSWORD"]})
    t0, t1 = ts(a.since), ts(a.till)
    try:
        host = api.call("host.get", {"filter": {"host": [a.host]}, "output": ["hostid"]})[0]["hostid"]
        items = api.call("item.get", {"hostids": host, "webitems": True,
                                      "filter": {"key_": list(KEYS.values())},
                                      "output": ["itemid", "key_", "value_type"]})
        by_key = {i["key_"]: i for i in items}
        hist = {}
        for name, key in KEYS.items():
            it = by_key[key]
            hist[name] = api.call("history.get", {"itemids": it["itemid"], "history": int(it["value_type"]),
                                                  "time_from": t0, "time_till": t1,
                                                  "sortfield": "clock", "sortorder": "ASC",
                                                  "output": "extend"})

        def near(name, clock):
            """Значення іншого елемента того самого опитування (мітки часу відрізняються на <= 2 с)."""
            for h in hist[name]:
                if abs(int(h["clock"]) - clock) <= 2:
                    return h["value"]
            return ""

        print(f"Веб-сценарій {SCENARIO}/{STEP}, вузол {a.host}, {a.since} - {a.till}")
        print(f"{'час':8} | {'код':>4} | {'fail':>4} | {'час, с':>7} | помилка")
        for h in hist["code"]:
            c = int(h["clock"])
            resp = near("time", c)
            resp = f"{float(resp):.3f}" if resp else ""
            print(f"{hms(c):8} | {h['value']:>4} | {near('fail', c):>4} | {resp:>7} | {near('error', c)[:90]}")

        events = api.call("event.get", {"hostids": host, "source": 0, "object": 0,
                                        "time_from": t0, "time_till": t1,
                                        "sortfield": ["clock"], "sortorder": "ASC",
                                        "output": ["clock", "name", "value"]})
        print("\nПодії тригерів вузла:")
        for e in events:
            state = "PROBLEM" if e["value"] == "1" else "OK"
            print(f"{hms(e['clock'])} | {state:7} | {e['name']}")
        if not events:
            print("немає")
    finally:
        api.call("user.logout", [])
    return 0


if __name__ == "__main__":
    sys.exit(main())
