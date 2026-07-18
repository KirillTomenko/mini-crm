"""
Turns raw CRM rows into the summary numbers + row data that get written to
a Google Sheet.

Note on the "average = total" bug from the original course version: it came
from summing amounts into a running total and then reusing that same
variable as the average, instead of dividing by the row count. Fixed here
by computing sum and count independently and never aliasing one to the
other.
"""
from collections import Counter
from typing import Any


def build_client_report(clients: list[dict]) -> dict[str, Any]:
    total = len(clients)
    with_company = sum(1 for c in clients if c.get("company"))
    without_company = total - with_company
    company_counts = Counter(c["company"] for c in clients if c.get("company"))
    top_company, top_company_count = (company_counts.most_common(1) or [(None, 0)])[0]
    active = sum(1 for c in clients if c.get("status") == "active")
    archived = total - active

    summary = {
        "Всего клиентов": total,
        "Активных": active,
        "Архивных": archived,
        "С указанной компанией": with_company,
        "Без компании": without_company,
        "Самая частая компания": top_company or "—",
        "Клиентов у этой компании": top_company_count,
    }
    rows = [
        [c["id"], c["name"], c.get("company") or "", c.get("email") or "",
         c.get("phone") or "", c["status"], c["created_at"]]
        for c in clients
    ]
    headers = ["ID", "Имя", "Компания", "Email", "Телефон", "Статус", "Создан"]
    return {"summary": summary, "headers": headers, "rows": rows}


def build_deal_report(deals: list[dict]) -> dict[str, Any]:
    total = len(deals)
    amounts = [d.get("amount") or 0 for d in deals]
    total_amount = sum(amounts)
    # Fixed: average is total divided by count, computed independently —
    # not the running total re-used as-is.
    average_amount = (total_amount / total) if total else 0
    won = sum(1 for d in deals if d.get("status") == "won")
    lost = sum(1 for d in deals if d.get("status") == "lost")
    open_ = total - won - lost

    summary = {
        "Всего сделок": total,
        "Открытых": open_,
        "Выиграно": won,
        "Проиграно": lost,
        "Общая сумма": round(total_amount, 2),
        "Средняя сумма сделки": round(average_amount, 2),
    }
    rows = [
        [d["id"], d.get("client_id") or "", d["title"], d.get("amount") or 0,
         d["status"], d.get("close_date") or "", d["created_at"]]
        for d in deals
    ]
    headers = ["ID", "ID клиента", "Название", "Сумма", "Статус", "Дата закрытия", "Создана"]
    return {"summary": summary, "headers": headers, "rows": rows}


def build_task_report(tasks: list[dict]) -> dict[str, Any]:
    total = len(tasks)
    done = sum(1 for t in tasks if t.get("done"))
    pending = total - done

    summary = {
        "Всего задач": total,
        "Выполнено": done,
        "В работе": pending,
    }
    rows = [
        [t["id"], t.get("client_id") or "", t.get("deal_id") or "", t["title"],
         t.get("due_date") or "", "Да" if t.get("done") else "Нет", t["created_at"]]
        for t in tasks
    ]
    headers = ["ID", "ID клиента", "ID сделки", "Название", "Срок", "Выполнена", "Создана"]
    return {"summary": summary, "headers": headers, "rows": rows}
