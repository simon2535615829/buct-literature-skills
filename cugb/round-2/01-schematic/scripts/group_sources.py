"""Find passages where the original paper defines each row of the treatment table."""
import argparse
import csv
import re
from pathlib import Path


def clean(s):
    return " ".join(s.split())


def passages(table, paper, key):
    with table.open(encoding="utf-8-sig",newline="") as stream:
        groups=list(dict.fromkeys(row[key].strip() for row in csv.DictReader(stream)))
    patterns={g:re.compile(r"(?<!\w)"+re.escape(g)+r"(?!\w)",re.I) for g in groups}
    lines=paper.read_text(encoding="utf-8-sig").splitlines()
    for group,pattern in patterns.items():
        matches=[]
        for n,line in enumerate(lines,1):
            m=pattern.search(line)
            if not m or len(line.split())<5:
                continue
            coverage=sum(bool(p.search(line)) for p in patterns.values())
            rank=(coverage, bool(re.search(r"treat|control|grown|grew|light|applied|supplied",line,re.I)), -n)
            excerpt=clean(line[max(0,m.start()-150):m.end()+190])
            matches.append((rank,n,excerpt))
        print(group)
        for _,n,excerpt in sorted(matches,reverse=True)[:4]:
            print(f"  {paper.name}:{n} {excerpt}")


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("table",type=Path);ap.add_argument("paper",type=Path)
    ap.add_argument("--key",default="group")
    a=ap.parse_args()
    passages(a.table,a.paper,a.key)
