"""Read final speaker notes and evidence records against the case's rehearsal plan."""
import argparse
import json
from pathlib import Path
from pptx import Presentation

def review(deck,plan):
    pages=Presentation(deck).slides
    items=plan["pages"]
    if len(items)!=len(pages):
        raise ValueError("Plan must follow the final slide order, including any permitted backup pages")
    total=0
    report=[]
    for n,(slide,item) in enumerate(zip(pages,items),1):
        claim=slide.shapes.title.text.strip() if slide.shapes.title is not None else ""
        if claim!=item["visible_title"]:
            raise ValueError(f"Page {n} title or order changed")
        notes=slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""
        if not notes.strip() or not item.get("source") or item["seconds"]<0:
            raise ValueError(f"Check notes, evidence locator and timing on page {n}")
        if item.get("backup"):
            if item["seconds"]!=0:
                raise ValueError(f"Backup page {n} contributes time to the main talk")
        else:
            total+=item["seconds"]
        report.append({"page":n,"title":claim,"source":item["source"],"planned_seconds":item["seconds"]})
    for card in plan.get("questions",[]):
        if not 1<=card["page"]<=len(pages) or not all(card.get(k) for k in ("question","answer","source")):
            raise ValueError("Each Q&A card needs an actual page, answer and source locator")
    return {"audience":plan["audience"],"goal":plan["goal"],"planned_seconds":total,
            "budget_seconds":plan["budget_seconds"],"over_by_seconds":max(0,total-plan["budget_seconds"]),
            "pages":report,"questions":plan.get("questions",[])}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("deck",type=Path)
    p.add_argument("plan",type=Path)
    a=p.parse_args()
    print(json.dumps(review(a.deck,json.loads(a.plan.read_text(encoding="utf-8"))),ensure_ascii=False,indent=2))
