"""Универсальная оболочка ЭС: не содержит правил вольной борьбы."""

class Conflict(ValueError):
    """Два правила дали разные значения одному факту."""

def forward(rules, answers):
    """Прямой вывод до неподвижной точки; сохраняем историю вывода."""
    facts = dict(answers)
    trace = []
    fired = set()
    changed = True
    while changed:
        changed = False
        for rule in rules:
            if rule["id"] in fired:
                continue
            if all(facts.get(k) == v for k, v in rule["conditions"].items()):
                key, value = rule["fact"], rule["value"]
                if key in facts and facts[key] != value:
                    raise Conflict(f"Противоречие для {key}: {facts[key]} / {value}")
                facts[key] = value
                fired.add(rule["id"])
                trace.append(rule)
                changed = True
    return facts, trace


def missing(key, value, facts, rules, questions, visited=()):
    """Обратный поиск: какие исходные факты нужны для гипотезы key=value?
    None — гипотеза несовместима; [] — уже доказана; список — надо спросить.
    """
    if key in facts:
        return [] if facts[key] == value else None
    if key in questions:
        return [key] if value in questions[key]["options"] else None
    if key in visited:
        return None
    for rule in rules:
        if rule["fact"] != key or rule["value"] != value:
            continue
        required = []
        for k, v in rule["conditions"].items():
            part = missing(k, v, facts, rules, questions, visited + (key,))
            if part is None:
                break
            required.extend(part)
        else:
            return list(dict.fromkeys(required))
    return None


def consult(topic, answers, topics, questions, all_rules):
    """Результат консультации либо следующий содержательный вопрос."""
    rules = [r for r in all_rules if r["topic"] == topic]
    goal = topics[topic]["goal"]
    facts, trace = forward(rules, answers)
    if goal in facts:
        return {"result": facts[goal], "trace": trace, "facts": facts}
    for rule in rules:
        if rule["fact"] != goal:
            continue
        required = missing(goal, rule["value"], facts, rules, questions)
        if required:
            return {"question": required[0], "trace": trace, "facts": facts}
    return {"error": "Не найдено заключение: проверьте базу знаний.",
            "trace": trace, "facts": facts}
