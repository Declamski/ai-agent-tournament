"""Summarise pool_*.log / h2h_*.log into one table. usage: table.py DIR suffix cand..."""
import re, sys
d, suf, cands = sys.argv[1], sys.argv[2], sys.argv[3:]
rows = {}
for c in ["team"] + cands:
    try:
        for l in open(f"{d}/pool_{c}{suf}.log"):
            m = re.match(r"\| (.+?) \| ([\d.]+)%", l)
            if m and not l.startswith("| Opp"): rows.setdefault(m.group(1).strip("*"), {})[c] = float(m.group(2))
    except FileNotFoundError: pass
for k, v in rows.items(): print(f"{k:28s}", " ".join(f"{v.get(c, 0):7.1f}" for c in ["team"] + cands))
for c in cands:
    try: print(c, "h2h", open(f"{d}/h2h_{c}{suf}.log").read().split("\n")[2][:60])
    except Exception: pass
