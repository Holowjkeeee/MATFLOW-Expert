"""Представление: безопасное формирование HTML; бизнес-правил здесь нет."""
from html import escape
from knowledge import TOPICS, QUESTIONS, RESULTS, RULES
from consultation import evaluate, label

def e(value):
    return escape(str(value), quote=True)

def shell(title, main):
    return f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} — MATFLOW Советник</title><link rel="stylesheet" href="/style.css"></head>
<body><header><div class="top"><a href="/" class="brand">MATFLOW <span>Советник</span></a><nav><a href="/">Консультации</a><a href="/operator">Секундометрист</a><a href="/rules">База знаний</a></nav></div></header>
<main>{main}</main><footer>Учебная экспертная система · Вольная борьба · Окончательное решение принимает судейская коллегия</footer></body></html>"""

def home():
    cards = "".join(f'<a class="topic" href="/consult?topic={e(k)}"><span class="num">{i:02}</span><div><h2>{e(t["title"])}</h2><p>{e(t["description"])}</p></div><b class="arrow">→</b></a>'
                    for i,(k,t) in enumerate(TOPICS.items(),1))
    cards += '<a class="topic operator-topic" href="/operator"><span class="num">08</span><div><h2>Помощник секундометриста</h2><p>Судейские сигналы, согласование оценок, счёт и время.</p></div><b class="arrow">→</b></a>'
    return shell("Консультации",f'<div class="lead"><p class="eyebrow">ПОМОЩНИК СЕКРЕТАРЯ</p><h1>Что нужно решить?</h1><p>Выберите ситуацию. Ответьте на несколько уточняющих вопросов и получите рекомендацию со ссылками на правила.</p></div><div class="topics">{cards}</div><aside class="notice">Если информации недостаточно, выберите «Не знаю». Система не будет угадывать и подскажет, что уточнить.</aside>')

def hidden(topic, answers):
    return f'<input type="hidden" name="topic" value="{e(topic)}">' + "".join(
        f'<input type="hidden" name="a" value="{e(k)}:{e(v)}">' for k,v in answers.items())

def history(answers):
    if not answers:
        return '<p class="empty">Здесь появятся ваши ответы.</p>'
    return '<ol class="history">' + "".join(
        f'<li><span>{e(QUESTIONS[k]["title"])}</span><strong>{e(label(k,v))}</strong></li>'
        for k,v in answers.items()) + '</ol>'

def trace_html(trace):
    items = ""
    for r in trace:
        conditions = "; ".join((QUESTIONS[k]["title"]+" — "+label(k,v)) if k in QUESTIONS else label(k,v)
                               for k,v in r["conditions"].items())
        items += f'<li><div class="rule-name">{e(r["id"])} · {e(r["why"])}</div><p><b>Если:</b> {e(conditions)}</p><p><b>То:</b> {e(label(r["fact"],r["value"]))}</p><small>{e(r["source"])}</small></li>'
    return '<ol class="trace">' + items + '</ol>'

def consultation_page(topic, answers):
    state = evaluate(topic, answers)
    t = TOPICS[topic]
    head = f'<a class="backlink" href="/">← Все консультации</a><p class="eyebrow">КОНСУЛЬТАЦИЯ</p><h1>{e(t["title"])}</h1>'
    fields = hidden(topic, answers)
    back = f'<form method="post" action="/consult">{fields}<button class="secondary" name="action" value="back">← Назад на вопрос</button></form>' if answers else ""
    if "question" in state:
        key = state["question"]
        q = QUESTIONS[key]
        options = "".join(f'<button class="option" name="answer" value="{e(v)}">{e(text)} <span>→</span></button>'
                          for v,text in q["options"].items())
        content = f'<section class="panel"><div class="step">Вопрос {len(answers)+1}</div><h2>{e(q["title"])}</h2><p class="help">{e(q["help"])}</p><form method="post" action="/consult">{fields}<input type="hidden" name="question" value="{e(key)}"><div class="options">{options}</div></form><div class="controls">{back}<a class="secondary" href="/consult?topic={e(topic)}">Начать заново</a></div></section>'
    elif "result" in state:
        res = RESULTS[state["result"]]
        levels = {"ok":"РЕКОМЕНДАЦИЯ","stop":"СНАЧАЛА УСТРАНИТЕ ПРИЧИНУ","review":"НУЖНО УТОЧНЕНИЕ"}
        content = f'<section class="panel result {e(res["level"])}"><p class="status">{levels[res["level"]]}</p><h2>{e(res["title"])}</h2><p class="action">{e(res["action"])}</p><div class="controls">{back}<a class="primary" href="/">Новая консультация</a></div></section><section class="panel explanation"><h2>Почему система так решила</h2><p class="help">Цепочка сработавших правил в порядке вывода.</p>{trace_html(state["trace"])}</section>'
    else:
        content = f'<section class="panel result review"><h2>Не удалось получить заключение</h2><p>{e(state.get("error"))}</p>{back}</section>'
    return shell(t["title"], f'{head}<div class="workspace"><div>{content}</div><aside class="panel sidebar"><h2>Ваши ответы</h2>{history(answers)}</aside></div>')

def rules_page():
    blocks = []
    for key,t in TOPICS.items():
        rules = [r for r in RULES if r["topic"]==key]
        blocks.append(f'<details class="panel"><summary>{e(t["title"])} <span>{len(rules)} правил</span></summary>{trace_html(rules)}</details>')
    from judge_knowledge import RULES as operator_rules
    blocks.append(f'<details class="panel"><summary>Помощник секундометриста <span>{len(operator_rules)} правил</span></summary>{trace_html(operator_rules)}</details>')
    return shell("База знаний",f'<a class="backlink" href="/">← Все консультации</a><h1>База знаний</h1><p class="help">{len(RULES)+len(operator_rules)} продукционных правил. Условия и заключения находятся в файлах knowledge.py и judge_knowledge.py. В этом разделе можно просмотреть их; редактирование выполняется в исходном коде.</p>'+"".join(blocks))

def operator_page(score=None, clock=None, values=None):
    """Отдельная панель: факты собираются сразу, а не по одному вопросу."""
    from judge_knowledge import VOTES
    v = values or {}
    def options(name, choices, default):
        return f'<select name="{name}">' + "".join(
            f'<option value="{e(k)}" {"selected" if v.get(name,default)==k else ""}>{e(t)}</option>'
            for k,t in choices.items()) + "</select>"
    def numberfield(name, default, maximum):
        return f'<input type="number" name="{name}" min="0" max="{maximum}" value="{e(v.get(name,default))}" required>'
    result = ""
    if score:
        fact = score["facts"]
        action = fact["score_action"]
        title = {"add":"Внести согласованные баллы","keep":"Не начислять баллы","hold":"Пока не менять счёт"}[action]
        message = {"confirmed":"Руководитель ковра объявил оценку, соответствующую судейским сигналам.",
                   "wait":"Дождитесь объявления руководителя ковра. Отсутствие сигнала не означает нулевую оценку.",
                   "clarify":"Уточните решение у руководителя ковра. Не определяйте результат самостоятельно."}[fact["decision"]]
        r,b = score["proposed"]
        alert = '<p class="notice warning">Разница 10 или более! Сообщите руководителю ковра. Окончание схватки подтверждает судейская бригада после завершения действия.</p>' if fact["bout_action"]=="alert" else ""
        result = f'<section class="panel result {"ok" if action in ("add","keep") else "review"}"><p class="status">ЭКСПЕРТНАЯ РЕКОМЕНДАЦИЯ</p><h2>{title}</h2><p>{message}</p><p class="help">Предлагаемый счёт (после подтверждения оператором)</p><div class="scoreboard"><strong class="redscore">{r}</strong><span>:</span><strong class="bluescore">{b}</strong></div><p>Разница: {score["difference"]}</p>{alert}<details open><summary>Обоснование решения</summary>{trace_html(score["trace"])}</details></section>'
    clock_result = ""
    if clock:
        titles = {"gong":"Остановить секундомер и подать сигнал","start":"Запустить секундомер",
                  "stop":"Остановить секундомер","keep_running":"Продолжать отсчёт",
                  "keep_stopped":"Оставить секундомер остановленным"}
        clock_result=f'<section class="panel result ok"><h2>{titles[clock["facts"]["clock_action"]]}</h2>{trace_html(clock["trace"])}</section>'
    main=f"""<a class="backlink" href="/">← Все консультации</a>
    <p class="eyebrow">РАБОЧЕЕ МЕСТО</p><h1>Помощник секундометриста и оператора</h1>
    <p class="help">Проверка обычных технических оценок и действий с секундомером. Не заменяет руководителя ковра; пассивность, предупреждения, туше и челлендж требуют отдельной процедуры.</p>
    <section class="panel"><h2>Согласование оценок</h2><form method="post" action="/operator/score">
    <div class="scoreboard"><label class="redscore">Красный{numberfield("red",0,99)}</label><span>:</span><label class="bluescore">Синий{numberfield("blue",0,99)}</label></div>
    <div class="judge-grid"><label>Рефери (арбитр){options("referee",VOTES,"pending")}</label>
    <label>Боковой судья{options("side",VOTES,"pending")}</label>
    <label>Руководитель ковра — объявленная оценка{options("chair",VOTES,"pending")}</label></div>
    <p class="help">«Нет сигнала» отличается от явного решения «0 баллов». Указывайте только оценку за одно действие.</p>
    <button class="primary" type="submit">Проверить оценку</button></form></section>{result}
    <section class="panel"><h2>Секундомер</h2><p class="help">Для текущего периода схватки, не для перерыва.</p><form method="post" action="/operator/clock">
    <div class="judge-grid"><label>Остаток времени, секунд{numberfield("remaining",120,3600)}</label>
    <label>Секундомер{options("running",{"yes":"Идёт","no":"Остановлен"},"no")}</label>
    <label>Сигнал арбитра{options("signal",{"start":"Начать / возобновить","stop":"Остановить","none":"Нет нового сигнала"},"none")}</label></div>
    <button class="primary" type="submit">Проверить действие</button></form></section>{clock_result}
    <aside class="notice">Это консультант, а не официальное табло: предложенный счёт не записывается автоматически. Решение подтверждает судейская бригада.</aside>"""
    return shell("Помощник секундометриста",main)
