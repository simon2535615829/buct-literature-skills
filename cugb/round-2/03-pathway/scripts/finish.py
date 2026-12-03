"""Finish a self-drawn competition figure after verifying its real outputs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse,json,os
from figure import inspect
from check_layout import audit
from pair_labels import crossing_labels
from delivery import render_pair,open_pair

def run(src,out,preferred=None):
    case=json.loads((src/'case.json').read_text('utf-8-sig'))
    contract=case['output_contract'];result=out/'result.json'
    previous=json.loads(result.read_text('utf-8-sig')) if result.exists() else {}
    def status(value):
        temp=result.with_suffix('.pending')
        temp.write_text(json.dumps(dict(previous,case_id=case['case_id'],**contract,status=value),ensure_ascii=False,indent=2),'utf8')
        os.replace(temp,result)
    status('incomplete')
    svg=out/contract['figure'];inspect(svg)
    source=json.loads((out/contract['evidence']).read_text('utf-8-sig'))
    if not source:raise ValueError('Missing scientific evidence')
    engine,failures=render_pair(svg,svg.parent,preferred)
    for fmt in ('pdf','png'):
        default=svg.with_suffix('.'+fmt);target=out/contract[fmt]
        if default!=target:default.replace(target)
    with TemporaryDirectory() as wd:open_pair(out/contract['pdf'],out/contract['png'],Path(wd))
    flags=crossing_labels(svg,source)+audit(svg)
    if flags:raise ValueError('\n'.join(flags))
    status('complete')
    print('Opened PDF and PNG; verified renderer:',engine,'prior attempts:',failures)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--input',type=Path,default=Path('/input'));ap.add_argument('--out',type=Path,default=Path('/app/output'))
    ap.add_argument('--preferred',choices=['cairosvg','inkscape','rsvg-convert'])
    args=ap.parse_args();run(args.input,args.out,args.preferred)
