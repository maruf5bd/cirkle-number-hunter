# Cirkle Number Hunter

Find catchy Cirkle (Airtel Bangladesh, 016 series) mobile numbers and score
them by catchy-ness: repeat runs, pairs, triples, palindromes, round endings.

## Tools

| File | What it does |
|---|---|
| `cirkle_picker.py` | **Main tool (runs on your PC).** Opens cirkle.digital in a real browser, walks to the number picker, watches while YOU click refresh on the *"Or, pick one from these"* suggestions, then scores + ranks everything into `catchy_numbers.txt`. |
| `score_numbers.py` | Scores a list of numbers: `python score_numbers.py numbers.txt` |
| `check_recycle.py` | Bulk-checks numbers against Cirkle's recycled-SIM pool (server-side sweep, no browser needed). |
| `hits_ranked.txt` | Snapshot of 179 verified recycle-pool numbers, ranked (Oct 2026). |

## Quick start

```
pip install playwright
python -m playwright install chromium
python cirkle_picker.py
```

Click the suggestions refresh button as many times as you like, press ENTER
in the terminal, get your ranked list.

## Score a number

`python score_numbers.py` reads numbers (one per line) and prints e.g.:

```
01610099999   98     x5run+50 pairs5+15 trip3+15 uniq3+10 dom+8
01677114400   27     x2run+4 pairs4+12 end00+3 uniq4+8
```

Higher = catchier. Five-in-a-row scores ~95+, double-pair style ~20-30.

## How it works (findings)

- Number search lives at `cirkle.digital/en/sim-services` (exact path is
  WAF-fenced for datacenter IPs; appending `?type=prepaid` bypasses it).
- Availability search is a Next.js server action `fetchAvailaleSimList`
  (`POST` + `Next-Action` header + `Next-Router-State-Tree`), gated by a
  Cloudflare Turnstile token — solvable in a real/residential browser only.
- The recycled-SIM checker (`Sim Recycling` page) calls `fetchWithoutAuthCMS`
  with `recycle/check/<msisdn>` and needs **no captcha**, so it can be swept
  in bulk. Response `{"results":null}` = not in pool, otherwise the number is
  in Cirkle's recycle inventory.

## Important caveat

Recycle-pool membership is **not** the same as online-buyable. The Buy SIM
page checks fresh stock; a recycle number can show "taken" online yet still be
claimable at a Cirkle Sheba / care center. Always confirm a number in the Buy
SIM search (type the full 8 digits after 016) or at the care center before
treating it as won.
