"""Полный перебор конечных доменов и всех достижимых путей диалога."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from itertools import product
from knowledge import TOPICS, QUESTIONS, RULES, RESULTS
from consultation import evaluate, topic_questions
from judge_knowledge import VOTES, RULES as OP_RULES
from operator_advice import score_advice, clock_advice
import json

def audit():
    rows=[]; covered=set()
    for topic in TOPICS:
        qs=topic_questions(topic)
        combos=0; leaves=0; depth=0; seen=set()
        for vals in product(*(v["options"] for v in qs.values())):
            s=evaluate(topic,dict(zip(qs,vals)))
            assert "result" in s
            combos+=1
        def walk(a):
            nonlocal leaves,depth
            s=evaluate(topic,a)
            if "result" in s:
                leaves+=1;depth=max(depth,len(a))
                seen.update(r["id"] for r in s["trace"])
                return
            q=s["question"]
            assert q not in a
            for v in QUESTIONS[q]["options"]:walk({**a,q:v})
        walk({})
        expected={r["id"] for r in RULES if r["topic"]==topic}
        assert seen==expected
        covered.update(seen)
        rows.append(dict(topic=topic,rules=len(expected),activated=len(seen),full_combinations=combos,
                         dialogue_paths=leaves,max_questions=depth))
    seen=set()
    score_cases=0
    for scores in [(0,0),(8,0),(0,8)]:
        for a,b,c in product(VOTES,repeat=3):
            s=score_advice(*scores,a,b,c)
            seen.update(r["id"] for r in s["trace"])
            score_cases+=1
    clock_cases=0
    for values in product([0,1],["yes","no"],["start","stop","none"]):
        s=clock_advice(*values)
        seen.update(r["id"] for r in s["trace"])
        clock_cases+=1
    assert seen=={r["id"] for r in OP_RULES}
    totals={key:sum(row[key] for row in rows) for key in ("rules","activated","full_combinations","dialogue_paths")}
    return {"topics":rows,"totals":totals, "operator":{"rules":len(OP_RULES),"activated":len(seen),"score_cases":score_cases,"clock_cases":clock_cases},
            "total_rules":totals["rules"]+len(OP_RULES),"total_activated":totals["activated"]+len(seen)}
if __name__=="__main__":print(json.dumps(audit(),ensure_ascii=False,indent=2))
