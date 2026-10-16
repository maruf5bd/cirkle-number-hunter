#!/usr/bin/env python3
"""Check Cirkle recycled-SIM status for candidate numbers via site's server action.
POSTs to https://cirkle.digital/en/recycled-sim with Next-Action header.
Result line `1:{...}` contains {"results":null} (not in list) or data (HIT).
"""
import re
import sys
import time
import urllib.request

URL = "https://cirkle.digital/en/recycled-sim"
ACTION = "604caf5c12ff3b6c2e44bd531eaa231cfd7bbcf6ba"
TREE = ('%5B%22%22%2C%7B%22children%22%3A%5B%5B%22locale%22%2C%22en%22%2C%22d%22%5D%2C'
        '%7B%22children%22%3A%5B%22recycled-sim%22%2C%7B%22children%22%3A%5B%22__PAGE__'
        '%22%2C%7B%7D%2Cnull%2Cnull%5D%7D%2Cnull%2Cnull%5D%7D%2Cnull%2Cnull%5D%7D%2Cnull%2Cnull%2Ctrue%5D')
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")

_HIT_RE = re.compile(r'^1:(.*)$', re.M)


def check(msisdn, timeout=30):
    """msisdn: '016XXXXXXXX' (11 digits). Returns (status, raw_result_line)."""
    body = ('["recycle/check/%s",'
            '{"method":"GET","headers":{"brand":"ROBI","Content-Type":"application/json"}}]') % msisdn
    req = urllib.request.Request(
        URL, data=body.encode(),
        headers={"User-Agent": UA,
                 "Content-Type": "text/plain;charset=UTF-8",
                 "Accept": "text/x-component",
                 "Accept-Encoding": "gzip, deflate",
                 "Next-Action": ACTION,
                 "Next-Router-State-Tree": TREE})
    last_err = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    import gzip as _gz
                    text = _gz.decompress(raw).decode("utf-8", "replace")
                else:
                    text = raw.decode("utf-8", "replace")
            m = _HIT_RE.search(text)
            if not m:
                return ("PARSE_FAIL", text[:120])
            line = m.group(1).strip()
            if '"results":null' in line:
                return ("MISS", line)
            return ("HIT", line)
        except Exception as e:  # noqa: BLE001 - retry transient errors
            last_err = e
            time.sleep(2 + attempt * 2)
    return ("ERROR", repr(last_err)[:120])


def main(nums):
    hits, misses, errs = [], [], []
    for i, n in enumerate(nums):
        status, raw = check(n)
        tag = {
            "HIT": "HIT ", "MISS": "miss", "ERROR": "ERR ",
            "PARSE_FAIL": "PARSE"}[status]
        print(f"[{i+1}/{len(nums)}] {n} -> {tag} {raw[:160]}", flush=True)
        if status == "HIT":
            hits.append((n, raw))
        elif status == "MISS":
            misses.append(n)
        else:
            errs.append((n, status, raw))
        time.sleep(0.4)
    print("\n===== SUMMARY =====")
    print(f"checked={len(nums)} hits={len(hits)} misses={len(misses)} errors={len(errs)}")
    for n, raw in hits:
        print(f"HIT: {n} :: {raw[:300]}")
    for n, s, r in errs:
        print(f"{s}: {n} :: {r[:150]}")


if __name__ == "__main__":
    arg = sys.argv[1:]
    if len(arg) == 1 and arg[0].startswith("@"):
        with open(arg[0][1:]) as f:
            arg = [a.strip() for a in f if a.strip()]
    main([a.strip() for a in arg if a.strip()])
