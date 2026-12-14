"""Именованные контрольные случаи по замечаниям к курсовой."""
import unittest
from knowledge import RULES
from judge_knowledge import RULES as OP_RULES
from consultation import evaluate
from operator_advice import score_advice, clock_advice

# Ожидаемые результаты заданы независимо от машины вывода.
# Ст. 32 ч. II, приказ Минспорта России от 16.04.2026 № 316.
# Для неполных фактов применяется локальная защитная ветвь модели.
TIE_SOURCE = "Приказ Минспорта России от 16.04.2026 № 316, часть II, ст. 32, табл. 6"
TIE_CASES = [
    ("R01", {"time_end":"no"}, "not_tie", ["T01"], "Граница применимости: нет условия равенства по окончании времени"),
    ("R02", {"time_end":"unknown"}, "verify", ["T02"], "Локальная ветвь: не подтверждена применимость"),
    ("R03", {"time_end":"yes","quality":"red"}, "red_wins", ["T03"], "Критерий 1"),
    ("R04", {"time_end":"yes","quality":"blue"}, "blue_wins", ["T04"], "Критерий 1"),
    ("R05", {"time_end":"yes","quality":"unknown"}, "verify", ["T06"], "Локальная ветвь: неизвестно качество"),
    ("R06", {"time_end":"yes","quality":"equal","cautions":"red"}, "red_wins", ["T05","T07"], "Критерий 2"),
    ("R07", {"time_end":"yes","quality":"equal","cautions":"blue"}, "blue_wins", ["T05","T08"], "Критерий 2"),
    ("R08", {"time_end":"yes","quality":"equal","cautions":"unknown"}, "verify", ["T05","T10"], "Локальная ветвь: неизвестны предупреждения"),
    ("R09", {"time_end":"yes","quality":"equal","cautions":"equal","last":"red"}, "red_wins", ["T05","T09","T11"], "Критерий 3"),
    ("R10", {"time_end":"yes","quality":"equal","cautions":"equal","last":"blue"}, "blue_wins", ["T05","T09","T12"], "Критерий 3"),
    ("R11", {"time_end":"yes","quality":"equal","cautions":"equal","last":"unknown"}, "verify", ["T05","T09","T13"], "Локальная ветвь: неизвестно последнее действие"),
    ("R12", {"time_end":"yes","quality":"red","cautions":"blue","last":"blue"}, "red_wins", ["T03"], "Приоритет критерия 1 над 2 и 3"),
    ("R13", {"time_end":"yes","quality":"equal","cautions":"blue","last":"red"}, "blue_wins", ["T05","T08"], "Приоритет критерия 2 над 3"),
    ("R14", {"time_end":"yes","quality":"blue","cautions":"red","last":"red"}, "blue_wins", ["T04"], "Приоритет критерия 1 над 2 и 3"),
    ("R15", {"time_end":"yes","quality":"equal","cautions":"red","last":"blue"}, "red_wins", ["T05","T07"], "Приоритет критерия 2 над 3"),
]

CLOCK_CASES = [
    ("C01",0,"yes","none","gong"),
    ("C02",42,"no","start","start"),
    ("C03",42,"yes","start","keep_running"),
    ("C04",42,"yes","stop","stop"),
    ("C05",42,"no","stop","keep_stopped"),
    ("C06",42,"yes","none","keep_running"),
    ("C07",42,"no","none","keep_stopped"),
]
# При нулевом остатке сигнал/состояние уже не определяют результат.
CLOCK_CASES += [("C01",0,r,s,"gong") for r in ("yes","no")
                for s in ("start","stop","none") if (r,s)!=("yes","none")]

def signature(rule):
    return (rule["topic"], tuple(sorted(rule["conditions"].items())),
            rule["fact"], rule["value"])

class ReviewTests(unittest.TestCase):
    def test_global_unique_productions(self):
        rules=RULES+OP_RULES
        self.assertEqual(len(rules),109)
        self.assertGreaterEqual(len(rules),40)
        self.assertEqual(len({r["id"] for r in rules}),len(rules))
        self.assertEqual(len({signature(r) for r in rules}),len(rules))

    def test_tie_all_terminal_paths(self):
        for case,answers,expected,trace,reason in TIE_CASES[:11]:
            with self.subTest(case=case):
                result=evaluate("tie",answers)
                self.assertEqual(result["result"],expected)
                self.assertEqual([r["id"] for r in result["trace"]],trace)

    def test_tie_priority(self):
        for case,answers,expected,trace,reason in TIE_CASES[11:]:
            with self.subTest(case=case):
                result=evaluate("tie",answers)
                self.assertEqual(result["result"],expected)
                self.assertEqual([r["id"] for r in result["trace"]],trace)

    def test_all_clock_decisions(self):
        for rule,seconds,running,signal,expected in CLOCK_CASES:
            with self.subTest(rule=rule,seconds=seconds,running=running,signal=signal):
                result=clock_advice(seconds,running,signal)
                self.assertEqual(result["facts"]["clock_action"],expected)
                self.assertEqual([r["id"] for r in result["trace"]],[rule])

    def test_operator_illustration(self):
        result=score_advice(0,0,"red4","red2","red2")
        self.assertEqual(result["proposed"],[2,0])
        self.assertEqual(result["facts"]["bout_action"],"continue")
        self.assertEqual([r["id"] for r in result["trace"]],["J03","J08","J11","J14"])

    def test_unknown_all_admission_steps(self):
        keys=("listed","medical","docs","age","weighed","weight")
        for i,k in enumerate(keys):
            with self.subTest(question=k):
                result=evaluate("admission",{**{x:"yes" for x in keys[:i]},k:"unknown"})
                self.assertEqual(result["result"],"verify")
                self.assertEqual(result["trace"][-1]["id"],f"A{11+i:02}")
