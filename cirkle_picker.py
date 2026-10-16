#!/usr/bin/env python3
"""Cirkle catchy-number harvester + scorer (runs on YOUR computer).

SETUP (once):
    pip install playwright
    python -m playwright install chromium

RUN:
    python cirkle_picker.py

WHAT IT DOES:
  1. Opens cirkle.digital in a real browser window (your connection passes
     the captcha automatically).
  2. Walks you to the "choose a number" page.
  3. YOU click the suggestions refresh button as many times as you like.
     The script watches the page and collects every 016 number it sees.
  4. Press ENTER in this terminal when done -> it scores every number for
     catchy-ness (repeats, runs, palindromes, round endings) and saves a
     ranked list to catchy_numbers.txt.
"""

import re
import threading
import time
from collections import Counter

NUMBER_RE = re.compile(r'[\d][\d\s-]{8,22}\d')
FULL_RE = re.compile(r'(?:88)?(016\d{8})')


def extract_numbers(page_text):
    """Pull 016xxxxxxxxx numbers out of visible page text.

    Handles plain (01616100200), country-code (8801616100200) and the
    site's dashed display format (01616-100-200).
    """
    found = set()
    for chunk in NUMBER_RE.finditer(page_text or ''):
        digits = re.sub(r'\D', '', chunk.group(0))
        for m in FULL_RE.finditer(digits):
            found.add(m.group(1))
    return found


def runs(s):
    out, cur = [], 1
    for i in range(1, len(s)):
        if s[i] == s[i - 1]:
            cur += 1
        else:
            out.append(cur)
            cur = 1
    out.append(cur)
    return out


def score(num):
    """Catchy-ness score for an 016 number. Higher = catchier."""
    s = re.sub(r'^(?:\+?88016|016)', '', num)
    if len(s) != 8 or not s.isdigit():
        return 0, ['bad-format']
    pts, why = 0, []
    mx = max(runs(s))
    if mx >= 2:
        p = {2: 4, 3: 12, 4: 28, 5: 50, 6: 80, 7: 120, 8: 170}[min(mx, 8)]
        pts += p
        why.append(f'x{mx}run+{p}')
    pairs = sum(1 for i in range(7) if s[i] == s[i + 1])
    if pairs:
        pts += pairs * 3
        why.append(f'pairs{pairs}+{pairs * 3}')
    triples = sum(1 for i in range(6) if s[i] == s[i + 1] == s[i + 2])
    if triples:
        pts += triples * 5
        why.append(f'trip{triples}+{triples * 5}')
    if s == s[::-1]:
        pts += 18
        why.append('palin+18')
    elif any(s[i:i + 6] == s[i:i + 6][::-1] for i in range(3)):
        pts += 9
        why.append('pal6+9')
    if s[:4] == s[4:] or s[:2] * 4 == s:
        pts += 10
        why.append('block+10')
    elif s[:2] == s[2:4] == s[4:6] or s[2:4] == s[4:6] == s[6:8]:
        pts += 7
        why.append('3xpair+7')
    seq = dseq = best = 1
    for i in range(1, 8):
        d = int(s[i]) - int(s[i - 1])
        if d == 1:
            seq, dseq = seq + 1, 1
            best = max(best, seq)
        elif d == -1:
            dseq, seq = dseq + 1, 1
            best = max(best, dseq)
        else:
            seq = dseq = 1
    if best >= 4:
        p = {4: 7, 5: 14, 6: 24, 7: 38, 8: 55}[best]
        pts += p
        why.append(f'seq{best}+{p}')
    if s.endswith('0000'):
        pts += 12
        why.append('end0000+12')
    elif s.endswith('000'):
        pts += 6
        why.append('end000+6')
    elif s.endswith('00'):
        pts += 3
        why.append('end00+3')
    if int(s) % 10000 == 0:
        pts += 6
        why.append('round10k+6')
    elif int(s) % 1000 == 0:
        pts += 3
        why.append('round1k+3')
    if s.startswith('0'):
        pts += 3
        why.append('lead0+3')
    uniq = len(set(s))
    pts += (8 - uniq) * 2
    why.append(f'uniq{uniq}+{(8 - uniq) * 2}')
    if Counter(s).most_common(1)[0][1] >= 5:
        pts += 8
        why.append('dom+8')
    return pts, why


def main():
    from playwright.sync_api import sync_playwright

    stop = threading.Event()
    seen = set()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=False)
        page = browser.new_page(locale='en-US')
        print('Opening Cirkle SIM services ...')
        page.goto('https://cirkle.digital/en/sim-services',
                  wait_until='domcontentloaded', timeout=60000)
        page.wait_for_timeout(6000)
        if 'Request Rejected' in (page.content() or ''):
            print('Direct page blocked, retrying with fallback URL ...')
            page.goto('https://cirkle.digital/en/sim-services?type=prepaid',
                      wait_until='domcontentloaded', timeout=60000)
            page.wait_for_timeout(6000)
        try:
            page.locator('button:has-text("Accept Cookies")').click(timeout=8000)
        except Exception:  # noqa: BLE001 - banner may be absent
            pass
        page.wait_for_timeout(1000)

        print('Clicking through to the number picker ...')
        try:
            page.locator('button:has-text("Buy Now")').first.click(timeout=15000)
            page.wait_for_timeout(7000)
            page.locator('button:has-text("Buy Now")').first.click(timeout=15000)
            page.wait_for_timeout(8000)
        except Exception as e:  # noqa: BLE001 - let user continue manually
            print(f'Auto-navigation incomplete ({e}). Please click through to '
                  f'"Search a mobile number" yourself.')

        print('\n>>> Now click the suggestions REFRESH button as many times as '
              'you like.')
        print('>>> The script collects every number it sees.')
        print('>>> Press ENTER here when finished.\n')

        def watcher(pg):
            while not stop.is_set():
                try:
                    text = pg.evaluate('document.body ? document.body.innerText : ""')
                except Exception:  # noqa: BLE001 - page may be busy
                    text = ''
                new = extract_numbers(text) - seen
                if new:
                    seen.update(new)
                    print(f'  collected {len(seen)} numbers ...', flush=True)
                time.sleep(2)

        t = threading.Thread(target=watcher, args=(page,), daemon=True)
        t.start()
        try:
            input()
        finally:
            stop.set()
            t.join(timeout=5)
        browser.close()

    rows = [(n, *score(n)) for n in seen]
    rows.sort(key=lambda r: -r[1])
    print(f'\n{"number":<14}{"score":<7}why')
    lines = []
    for n, p, w in rows:
        line = f'{n}  ({p})'
        lines.append(line)
        print(f'{n:<14}{p:<7}{" ".join(w)}')
    detailed = '\n'.join(
        f'{n:<14}{p:<7}{" ".join(w)}' for n, p, w in rows)
    with open('catchy_numbers.txt', 'w') as f:
        f.write(f'Ranked catchy numbers ({len(rows)} total)\n\n' + detailed + '\n')
    print(f'\nSaved {len(rows)} ranked numbers to catchy_numbers.txt')


if __name__ == '__main__':
    main()
