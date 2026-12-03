"""Make a readable correlation diagram with one traceable row per pairing."""
import argparse,json
from pathlib import Path
from table_figure import build
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input',type=Path,default=Path('/input'));ap.add_argument('--out',type=Path,default=Path('/app/output'))
    ap.add_argument('--file',default='paper.xml');ap.add_argument('--table',required=True)
    ap.add_argument('--rows',nargs='+',required=True);ap.add_argument('--columns',nargs='+',required=True)
    ap.add_argument('--title',required=True);ap.add_argument('--context',required=True)
    ap.add_argument('--interpretation',required=True);ap.add_argument('--locator',required=True)
    a=ap.parse_args();plan=dict(mode='correlations',title=a.title,context=a.context,sets=[dict(file=a.file,table=a.table,rows=a.rows,columns=a.columns)],notes=[dict(file=a.file,text=a.interpretation,locator=a.locator)])
    build(plan,a.input,a.out,json.loads((a.input/'case.json').read_text('utf-8-sig')))
if __name__=='__main__':main()
