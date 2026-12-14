"""Подготовка фактов и расчёт предлагаемого счёта; универсальный forward не изменён."""
from engine import forward
from judge_knowledge import RULES, VOTES

SCORE_RULES = [r for r in RULES if r["id"].startswith("J")]
CLOCK_RULES = [r for r in RULES if r["id"].startswith("C")]

def number(value, name, maximum):
    if isinstance(value, bool) or not str(value).isdigit():
        raise ValueError(f"{name}: введите целое неотрицательное число.")
    n = int(value)
    if n > maximum:
        raise ValueError(f"{name}: значение должно быть от 0 до {maximum}.")
    return n

def score_advice(red, blue, referee, side, chair):
    red, blue = number(red,"Счёт красного",99), number(blue,"Счёт синего",99)
    if any(v not in VOTES for v in (referee,side,chair)):
        raise ValueError("Недопустимый сигнал судьи.")
    # Это подготовка фактов, а не принятие решения за судей.
    pair = "missing" if "pending" in (referee,side) else "same" if referee == side else "different"
    inputs = {"pair":pair, "announcement":"pending" if chair=="pending" else "known",
              "chair_match":"yes" if chair in (referee,side) else "no",
              "award_kind":"zero" if chair=="zero" else "points"}
    facts, _ = forward(SCORE_RULES, inputs)
    proposed = [red, blue]
    if facts["score_action"] == "add":
        index = 0 if chair.startswith("red") else 1
        proposed[index] += int(chair[-1])
    # Второй проход с дополнительным вычисленным фактом.
    inputs["gap"] = "reached" if abs(proposed[0]-proposed[1]) >= 10 else "under"
    facts, trace = forward(SCORE_RULES, inputs)
    return {"facts":facts,"trace":trace,"before":[red,blue],"proposed":proposed,
            "difference":abs(proposed[0]-proposed[1]),"referee":referee,"side":side,"chair":chair}

def clock_advice(remaining, running, signal):
    remaining = number(remaining,"Остаток времени (секунды)",3600)
    if running not in ("yes","no") or signal not in ("start","stop","none"):
        raise ValueError("Недопустимое состояние секундомера.")
    facts, trace = forward(CLOCK_RULES, {"clock_expired":"yes" if remaining==0 else "no",
                                         "clock_running":running,"signal":signal})
    return {"facts":facts,"trace":trace,"remaining":remaining}
