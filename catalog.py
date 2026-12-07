# Разделы и услуги — один в один как в боте на скриншотах.
# (название, цена, "от" ли цена)
CATALOG = {
    "🦷 Гигиена": [
        ("Air Flow", 2500, False),
        ("Ультразвуковая чистка", 2500, False),
        ("Полировка пастой и щёткой", 2500, False),
        ("Комплексная профессиональная гигиена", 4500, False),
    ],
    "💊 Терапия": [
        ("Консультация", 500, False),
        ("Лечение кариеса", 5000, False),
        ("Реставрация", 8000, False),
        ("Эндодонтия", 8000, True),
    ],
    "🔪 Хирургия": [
        ("Удаление зуба", 4000, False),
        ("Сложное удаление", 6000, False),
        ("Удаление восьмёрок", 8000, True),
    ],
    "👑 Ортопедия": [
        ("Коронка металлокерамика", 14000, False),
        ("Коронка диоксид циркония", 18000, False),
        ("Винир E-max", 22000, False),
        ("Протез акриловый (1 челюсть)", 35000, False),
        ("Протез Т-Кристал (1 челюсть)", 40000, False),
    ],
    "🔩 Имплантация": [
        ("Установка импланта", 25000, False),
        ("Формирователь", 5000, False),
    ],
}


def money(n: int) -> str:
    """8000 -> '8 000'"""
    return f"{n:,}".replace(",", " ")


def price_label(price: int, is_from: bool) -> str:
    return f"{'от ' if is_from else ''}{money(price)}"


# название услуги -> (цена, от)
SERVICES = {name: (price, is_from)
            for items in CATALOG.values() for name, price, is_from in items}


def service_button(name: str, price: int, is_from: bool) -> str:
    return f"{name} — {price_label(price, is_from)}₽"
