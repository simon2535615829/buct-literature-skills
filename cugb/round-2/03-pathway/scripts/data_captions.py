"""Construct observed directions and extrema from the displayed cells."""
import re

direction=re.compile(r'\b(?:highest|lowest|largest|smallest|peak(?:ed|s)?|maximum|minimum|maxim[au]m?|minim[au]m?|positive(?:ly)?|negative(?:ly)?|increas\w*|decreas\w*|higher|lower|declin\w*|delay\w*|r\s*=)\b|最高|最低|峰值|正相关|负相关|升高|降低|下降|上升',re.I)

def scope_note(text,source_text=''):
    """Retain statistical/context sentences. Require verbatim evidence for an outside directional interpretation."""
    keep=[]
    for clause in re.split(r'(?<=[.!?。；;])\s+(?!\d)|(?<=[。；])',text):
        if not direction.search(clause) or (source_text and clause.strip() in source_text):
            keep.append(clause)
    return ' '.join(keep).strip()

def bounds(name,cells,vals,zh):
    numbers=[v for v,_ in vals]
    sides=[]
    for tag,fn in zip(('最低','最高') if zh else ('minimum','maximum'),(min,max)):
        target=fn(numbers)
        matches=[(c['row'],shown) for c,(v,shown) in zip(cells,vals) if v==target]
        rows=', '.join(row for row,_ in matches)
        sides.append(f'{tag} {matches[0][1]} ({rows})')
    return name+' — '+', '.join(sides)+'.'

def letters(raw):
    m=re.search(r'^\s*[+\-−]?(?:\d+(?:\.\d*)?|\.\d+)(?:\s*[±]\s*[\d.]+)?\s*([a-z]{1,4})(?=\s|[([]|$)',raw)
    return m[1] if m else ''

def grouping(cells,zh):
    entries=[f"{c['row']} ({letters(c['raw'])})" for c in cells if letters(c['raw'])]
    if not entries:return ''
    return ('原表分组字母：' if zh else 'Table group letters: ')+', '.join(entries)+'.'
