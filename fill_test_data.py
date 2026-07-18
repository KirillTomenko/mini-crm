"""
Fills the running CRM with ~1000 realistic-looking rows per table via the
HTTP API — useful for demoing the report export and for screenshots.

Usage (with the stack running via docker compose):
    python fill_test_data.py
"""
import random
from datetime import date, timedelta

import requests

API = "http://localhost:8000/api"

FIRST_NAMES = ["Иван", "Мария", "Алексей", "Ольга", "Дмитрий", "Екатерина", "Сергей",
               "Анна", "Павел", "Наталья", "Артём", "Юлия", "Максим", "Виктория"]
LAST_NAMES = ["Иванов", "Смирнова", "Кузнецов", "Попова", "Соколов", "Лебедева",
              "Новиков", "Морозова", "Волков", "Соловьёва"]
COMPANIES = ["ООО Ромашка", "ИП Кузнецов", "Ромашка Логистик", "Северный Ветер",
             "ТехноСтарт", "Альфа Групп", "БизнесПро", None, None]
DEAL_TITLES = ["Внедрение CRM", "Разработка сайта", "Настройка рекламы",
               "Аудит процессов", "Поддержка ПО", "Обучение персонала",
               "Интеграция с 1С", "Дизайн-проект"]
TASK_TITLES = ["Позвонить клиенту", "Отправить КП", "Согласовать договор",
               "Напомнить об оплате", "Провести встречу", "Подготовить отчёт"]


def rand_date(days_back=180, days_fwd=30):
    return (date.today() + timedelta(days=random.randint(-days_back, days_fwd))).isoformat()


def main(n=1000):
    client_ids = []
    for i in range(n):
        first, last = random.choice(FIRST_NAMES), random.choice(LAST_NAMES)
        payload = {
            "name": f"{first} {last}",
            "company": random.choice(COMPANIES),
            "email": f"{first.lower()}.{last.lower()}{i}@example.com",
            "phone": f"+7 9{random.randint(10,99)} {random.randint(100,999)}-{random.randint(10,99)}-{random.randint(10,99)}",
            "status": random.choices(["active", "archived"], weights=[85, 15])[0],
        }
        r = requests.post(f"{API}/clients", json=payload)
        client_ids.append(r.json()["id"])
    print(f"clients: {len(client_ids)}")

    deal_count = 0
    for i in range(n):
        payload = {
            "client_id": random.choice(client_ids) if random.random() > 0.1 else None,
            "title": random.choice(DEAL_TITLES),
            "amount": round(random.uniform(5000, 500000), 2),
            "status": random.choices(["open", "won", "lost"], weights=[40, 40, 20])[0],
            "close_date": rand_date(),
        }
        requests.post(f"{API}/deals", json=payload)
        deal_count += 1
    print(f"deals: {deal_count}")

    task_count = 0
    for i in range(n):
        payload = {
            "client_id": random.choice(client_ids) if random.random() > 0.2 else None,
            "title": random.choice(TASK_TITLES),
            "due_date": rand_date(days_back=10, days_fwd=45),
            "done": random.random() > 0.6,
        }
        requests.post(f"{API}/tasks", json=payload)
        task_count += 1
    print(f"tasks: {task_count}")


if __name__ == "__main__":
    main()
