#!/usr/bin/env python3
"""Score 016-numbers by catchy-ness. Higher = catchier. Scores the 8-digit
suffix after 016 (the part you actually choose)."""
import re
import sys
from collections import Counter


def runs(s):
    """lengths of maximal same-digit runs."""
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
    s = num.replace('-', '').replace(' ', '')
    s = re.sub(r'^(?:\+?88016|016)', '', s)  # strip +88016 / 016 -> 8-digit suffix
    if len(s) != 8 or not s.isdigit():
        return 0, ['bad-format']
    pts, why = 0, []

    rs = runs(s)
    mx = max(rs)
    if mx >= 2:  # longest same-digit run
        p = {2: 4, 3: 12, 4: 28, 5: 50, 6: 80, 7: 120, 8: 170}[min(mx, 8)]
        pts += p
        why.append(f'x{mx}run+{p}')
    pairs = sum(1 for i in range(7) if s[i] == s[i + 1])
    if pairs:  # every adjacent equal pair
        pts += pairs * 3
        why.append(f'pairs{pairs}+{pairs * 3}')
    triples = sum(1 for i in range(6) if s[i] == s[i + 1] == s[i + 2])
    if triples:
        pts += triples * 5
        why.append(f'trip{triples}+{triples * 5}')

    if s == s[::-1]:  # full palindrome
        pts += 18
        why.append('palin+18')
    elif any(s[i:i + 6] == s[i:i + 6][::-1] for i in range(3)):
        pts += 9
        why.append('pal6+9')

    if s[:4] == s[4:] or s[:2] * 4 == s or s[:4] == s[2:6] == s[:4]:  # ABAB blocks
        pts += 10
        why.append('block+10')
    elif len(s) == 8 and (s[:2] == s[2:4] == s[4:6] or s[2:4] == s[4:6] == s[6:8]):
        pts += 7
        why.append('3xpair+7')

    seq = dseq = best = 1  # sequential runs 1234 / 4321
    for i in range(1, 8):
        d = int(s[i]) - int(s[i - 1])
        if d == 1:
            seq, dseq, best = seq + 1, 1, max(best, seq + 1)
        elif d == -1:
            dseq, seq, best = dseq + 1, 1, max(best, dseq + 1)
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
    pts += (8 - uniq) * 2  # low digit variety reads catchy
    why.append(f'uniq{uniq}+{(8 - uniq) * 2}')

    c = Counter(s)
    if c.most_common(1)[0][1] >= 5:  # one digit dominates
        pts += 8
        why.append('dom+8')
    return pts, why


def main(path):
    with open(path) as f:
        nums = sorted({a.strip() for a in f if a.strip()})
    rows = [(n, *score(n)) for n in nums]
    rows.sort(key=lambda r: -r[1])
    print(f'{"number":<14}{"score":<7}why')
    for n, p, w in rows:
        print(f'{n:<14}{p:<7}{" ".join(w)}')


if __name__ == '__main__':
    main(sys.argv[1])
