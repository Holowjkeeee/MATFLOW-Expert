"""Декларативные правила рабочего места секундометриста/оператора."""
from knowledge import RU

SOURCE = RU + "; часть II, ст. 24, 28, 31, 41"
TIME_SOURCE = RU + "; часть II, ст. 29, 31"
TECH_SOURCE = RU + "; часть II, ст. 44"

VOTES = {"pending": "Нет сигнала / не объявлено", "zero": "Явно показано 0 баллов"}
for side, name in (("red", "Красному"), ("blue", "Синему")):
    for points in (1, 2, 4, 5):
        VOTES[f"{side}{points}"] = f"{name} +{points}"

RULES = []
def add(id, conditions, fact, value, why, source=SOURCE):
    RULES.append(dict(id=id, topic="operator", conditions=conditions,
                      fact=fact, value=value, why=why, source=source))

# Согласование обычных технических оценок. pending не равен zero.
add("J01", {"pair":"missing"}, "agreement", "incomplete",
    "Один или оба исходных судейских сигнала не известны.")
add("J02", {"pair":"same"}, "agreement", "consensus",
    "Арбитр и боковой судья показали одинаковую оценку.")
add("J03", {"pair":"different"}, "agreement", "dispute",
    "Оценки арбитра и бокового судьи различаются.")
add("J04", {"announcement":"pending"}, "decision", "wait",
    "Руководитель ковра ещё не объявил оценку; на табло ничего не менять.")
add("J05", {"agreement":"incomplete","announcement":"known"}, "decision", "clarify",
    "Не все исходные сигналы известны; уточните объявленную оценку у руководителя ковра.")
add("J06", {"agreement":"consensus","announcement":"known","chair_match":"yes"},
    "decision", "confirmed", "Объявленная оценка совпадает с согласованным мнением.")
add("J07", {"agreement":"consensus","announcement":"known","chair_match":"no"},
    "decision", "clarify", "Объявление отличается от согласованных оценок; требуется уточнение.")
add("J08", {"agreement":"dispute","announcement":"known","chair_match":"yes"},
    "decision", "confirmed", "Руководитель ковра присоединился к одному из двух мнений; получено большинство.")
add("J09", {"agreement":"dispute","announcement":"known","chair_match":"no"},
    "decision", "clarify", "Объявленная оценка не совпадает ни с одним мнением; уточните результат консультации судей.")
add("J10", {"decision":"confirmed","award_kind":"zero"}, "score_action", "keep",
    "Подтверждена нулевая оценка. Счёт не изменяется.")
add("J11", {"decision":"confirmed","award_kind":"points"}, "score_action", "add",
    "Внесите только объявленную и согласованную техническую оценку.")
add("J12", {"decision":"wait"}, "score_action", "hold",
    "Нет объявления руководителя; ожидайте.")
add("J13", {"decision":"clarify"}, "score_action", "hold",
    "До уточнения нельзя рекомендовать изменение счёта.")
add("J14", {"score_action":"add","gap":"under"}, "bout_action", "continue",
    "После начисления разница менее 10 баллов.", TECH_SOURCE)
add("J15", {"score_action":"add","gap":"reached"}, "bout_action", "alert",
    "После начисления достигнута разница 10 и более; сообщите руководителю ковра, не останавливая схватку самостоятельно.", TECH_SOURCE)
add("J16", {"score_action":"keep"}, "bout_action", "unchanged",
    "Нулевое решение не меняет счёт.")
add("J17", {"score_action":"hold"}, "bout_action", "unchanged",
    "Счёт сохранён до объявления или уточнения.")

# Секундомер: сигнал арбитра, фактическое состояние и остаток времени.
add("C01", {"clock_expired":"yes"}, "clock_action", "gong",
    "Регламентированное время истекло: остановите секундомер и подайте звуковой сигнал.", TIME_SOURCE)
add("C02", {"clock_expired":"no","signal":"start","clock_running":"no"}, "clock_action", "start",
    "Получен сигнал к началу/возобновлению, секундомер остановлен.", TIME_SOURCE)
add("C03", {"clock_expired":"no","signal":"start","clock_running":"yes"}, "clock_action", "keep_running",
    "Секундомер уже идёт; не сбрасывайте время.", TIME_SOURCE)
add("C04", {"clock_expired":"no","signal":"stop","clock_running":"yes"}, "clock_action", "stop",
    "Получен сигнал остановки; остановите отсчёт чистого времени.", TIME_SOURCE)
add("C05", {"clock_expired":"no","signal":"stop","clock_running":"no"}, "clock_action", "keep_stopped",
    "Секундомер уже остановлен; сохраните остаток времени.", TIME_SOURCE)
add("C06", {"clock_expired":"no","signal":"none","clock_running":"yes"}, "clock_action", "keep_running",
    "Нового сигнала нет; продолжайте текущий отсчёт.", TIME_SOURCE)
add("C07", {"clock_expired":"no","signal":"none","clock_running":"no"}, "clock_action", "keep_stopped",
    "Нового сигнала нет; не запускайте секундомер самостоятельно.", TIME_SOURCE)
