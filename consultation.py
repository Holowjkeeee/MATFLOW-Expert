"""Связь движка с базой знаний. Проверка допустимости входных ответов."""
from engine import consult
from knowledge import TOPICS, QUESTIONS, RULES, RESULTS


def topic_questions(topic):
    keys = {k for r in RULES if r["topic"] == topic for k in r["conditions"]}
    return {k: q for k, q in QUESTIONS.items() if k in keys}


def evaluate(topic, answers):
    if topic not in TOPICS:
        raise ValueError("Неизвестная консультация.")
    allowed = topic_questions(topic)
    for k, v in answers.items():
        if k not in allowed or v not in allowed[k]["options"]:
            raise ValueError("Недопустимый ответ.")
    return consult(topic, answers, TOPICS, QUESTIONS, RULES)


def replay(topic, pairs):
    """Не разрешаем подмену скрытых полей: ответы только на заданные вопросы."""
    answers = {}
    for key, value in pairs:
        state = evaluate(topic, answers)
        if key != state.get("question"):
            raise ValueError("Нарушена последовательность вопросов.")
        answers[key] = value
        evaluate(topic, answers)
    return answers


def label(key, value):
    if key in QUESTIONS:
        return QUESTIONS[key]["options"].get(value, value)
    if key == "advice":
        return RESULTS[value]["title"]
    names = {"docs_ok":"Документы проверены", "category_ok":"Категория подходит",
             "weight_ok":"Вес подтверждён", "large_bracket":"Большая сетка",
             "structure_ok":"Состав и сетки готовы", "error_confirmed":"Ошибка организатора подтверждена",
             "score_type":"Вид победы", "results_ok":"Результаты подтверждены",
             "places_ok":"Классификация проверена", "quality_equal":"Качество действий одинаковое", "cautions_equal":"Предупреждения одинаковы"}
    names.update({"pair":"Исходные сигналы", "announcement":"Объявление руководителя ковра",
                  "chair_match":"Объявление совпадает с одной из оценок", "award_kind":"Вид оценки",
                  "agreement":"Согласованность", "decision":"Решение по оценке",
                  "score_action":"Действие с табло", "gap":"Разница счёта",
                  "bout_action":"Дальнейшее действие", "clock_expired":"Время истекло",
                  "clock_running":"Секундомер запущен", "signal":"Сигнал арбитра",
                  "clock_action":"Действие с секундомером"})
    values = {"yes":"да", "no":"нет", "points":"баллы", "technical":"техническое превосходство",
              "missing":"сведения неполные","same":"одинаковые","different":"разные",
              "pending":"ожидается","known":"объявлено","zero":"ноль баллов","incomplete":"неполные",
              "consensus":"согласие","dispute":"разногласие","wait":"ждать объявления",
              "clarify":"уточнить","confirmed":"подтверждено","keep":"сохранить счёт","add":"внести баллы",
              "hold":"не менять счёт","under":"менее 10","reached":"10 или более","continue":"продолжить",
              "alert":"сообщить о техническом превосходстве","unchanged":"без изменения",
              "start":"запустить","stop":"остановить","none":"нет нового сигнала","gong":"остановить и подать сигнал",
              "keep_running":"сохранить отсчёт","keep_stopped":"оставить остановленным"}
    if key == "score_type" and value == "points":
        return "Вид победы: по баллам"
    return names.get(key,key) + ": " + values.get(value, str(value))
