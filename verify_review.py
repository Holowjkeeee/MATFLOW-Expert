"""Воспроизводимый запуск тестов и формирование артефактов проверки."""
import json
import hashlib
from pathlib import Path
import subprocess
import sys
import platform
import os
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"tests"))
from audit import audit
from test_review import TIE_CASES, TIE_SOURCE, CLOCK_CASES, signature
from knowledge import RULES
from judge_knowledge import RULES as OP_RULES
from consultation import evaluate
from operator_advice import score_advice, clock_advice
from engine import Conflict, forward

def dump(name, data):
    (ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def main():
    run=subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-v"],
                       cwd=ROOT,env={**os.environ,"PYTHONIOENCODING":"utf-8"},stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                       encoding="utf-8",errors="replace")
    metadata=f"Python {platform.python_version()} | {datetime.now(timezone.utc).isoformat()}\n"
    if run.returncode:
        (ROOT/"TEST_RESULTS.txt").write_text(metadata+run.stdout,encoding="utf-8")
        print(run.stdout)
        return run.returncode
    rules=RULES+OP_RULES
    coverage=audit()
    dump("AUDIT.json", coverage)
    dump("RULE_REGISTRY.json", rules)
    tie=[]
    for case,answers,expected,trace,reason in TIE_CASES:
        s=evaluate("tie",answers)
        actual_trace=[r["id"] for r in s["trace"]]
        passed=s["result"]==expected and actual_trace==trace
        assert passed,case
        tie.append(dict(case=case,input=answers,source=TIE_SOURCE,criterion=reason,
                        expected=expected,actual=s["result"],expected_trace=trace,
                        actual_trace=actual_trace,passed=passed))
    clock=[]
    for rule,seconds,running,signal,expected in CLOCK_CASES:
        s=clock_advice(seconds,running,signal)
        actual_trace=[r["id"] for r in s["trace"]]
        assert s["facts"]["clock_action"]==expected and actual_trace==[rule]
        clock.append(dict(rule=rule,seconds=seconds,running=running,signal=signal,
                          expected=expected,actual=s["facts"]["clock_action"],trace=actual_trace,passed=True))
    score=[]
    for case,args,proposed,action in [
        ("O1",(8,0,"red2","zero","pending"),[8,0],"hold"),
        ("O2",(8,0,"red2","zero","zero"),[8,0],"keep"),
        ("O3",(8,0,"red2","zero","red2"),[10,0],"add"),
        ("O4",(0,0,"red4","red2","red2"),[2,0],"add"),
    ]:
        s=score_advice(*args)
        assert s["proposed"]==proposed and s["facts"]["score_action"]==action
        score.append(dict(case=case,input=args,expected_score=proposed,actual_score=s["proposed"],
                          expected_action=action,actual_action=s["facts"]["score_action"],
                          bout_action=s["facts"]["bout_action"],trace=[r["id"] for r in s["trace"]],passed=True))
    dialogue=[]
    answers={}
    for key,value in [("called","yes"),("organizer","yes"),("next_round","no")]:
        s=evaluate("absence",answers)
        assert s["question"]==key
        answers[key]=value
        s=evaluate("absence",answers)
        dialogue.append(dict(answer={key:value},facts=s["facts"],trace=[r["id"] for r in s["trace"]],
                             next_question=s.get("question"),result=s.get("result")))
    assert dialogue[-1]["result"]=="redo_bout"
    conflict_rules=[dict(id="X1",conditions={"x":"yes"},fact="y",value="yes"),
                    dict(id="X2",conditions={"x":"yes"},fact="y",value="no")]
    try:
        forward(conflict_rules,{"x":"yes"})
    except Conflict as exc:
        conflict={"expected":"Conflict","actual":type(exc).__name__,"message":str(exc)}
    else:
        raise AssertionError("Conflict was not detected")
    evidence=dict(rule_count=len(rules),unique_ids=len({r["id"] for r in rules}),
                  unique_productions=len({signature(r) for r in rules}),
                  rule_files_sha256={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest()
                    for f in ("knowledge.py","judge_knowledge.py")},
                  tie_cases=tie,clock_cases=clock,score_cases=score,
                  dialogue=dialogue,conflict=conflict,coverage=coverage)
    assert evidence["rule_count"]==evidence["unique_ids"]==evidence["unique_productions"]==109
    dump("REVIEW_EVIDENCE.json",evidence)
    summary=(
        "\nREVIEW EVIDENCE\n"
        f"Rules: {len(rules)}; unique IDs: {evidence['unique_ids']}; unique logical signatures: {evidence['unique_productions']}\n"
        f"Tie cases: {len(tie)} passed; clock cases: {len(clock)} passed; score cases: {len(score)} passed\n"
        f"Conflict: {conflict['actual']} ({conflict['message']})\n"
        f"Dialogue: {dialogue[-1]['result']}; activated {dialogue[-1]['trace']}\n"
        "See REVIEW_EVIDENCE.json, RULE_REGISTRY.json and AUDIT.json for details.\n"
        + "\n".join(f"{r['case']}: {r['actual']}, trace={','.join(r['actual_trace'])}, PASS" for r in tie)+"\n")
    (ROOT/"TEST_RESULTS.txt").write_text(metadata+run.stdout+summary,encoding="utf-8")
    print(run.stdout+summary)
    return 0

if __name__=="__main__":
    raise SystemExit(main())
