import os
import sys
import tempfile

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Додаємо кореневу папку проєкту до шляху пошуку модулів
sys.path.insert(
    0,
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

import databas


def temporary_database():
    """Створює ізольовану тимчасову БД для кожного тесту."""

    class DatabaseContext:
        def __enter__(self):
            self.temp_dir = tempfile.TemporaryDirectory()
            db_path = os.path.join(self.temp_dir.name, "test.db")
            self.engine = create_engine(f"sqlite:///{db_path}")

            self.session_factory = sessionmaker(
                bind=self.engine,
                autoflush=False,
                autocommit=False
            )

            self.original_session = databas.SessionLocal
            databas.Base.metadata.create_all(bind=self.engine)
            databas.SessionLocal = self.session_factory

            return self.session_factory

        def __exit__(self, exc_type, exc_value, traceback):
            databas.SessionLocal = self.original_session
            self.engine.dispose()
            self.temp_dir.cleanup()

    return DatabaseContext()


def create_product(session, name="Тестовий товар", price=100.0):
    """Створює окрему категорію та товар."""

    category = databas.Category(name=f"Категорія для {name}")
    session.add(category)
    session.flush()

    product = databas.Product(
        name=name,
        description="Тестовий опис",
        price=price,
        category_id=category.id
    )

    session.add(product)
    session.flush()

    return product.product_id, category.id


def create_order(user_id, product_id, customer_name="Тестовий клієнт"):
    """Створює замовлення через реальний кошик."""

    databas.add_to_cart(user_id, product_id)

    return databas.create_order_from_cart(
        user_id,
        customer_name,
        "+380991112233",
        "Тестова адреса"
    )


# --------------------------------------------------
# ТЕСТ 19. Додавання нової категорії
# --------------------------------------------------

def test_add_category_success():
    print("\nТЕСТ 19. Додавання нової категорії")

    with temporary_database():
        result = databas.add_category("Напої")

        assert result is True
        assert len(databas.get_categories()) == 1
        assert databas.get_categories()[0].name == "Напої"

        print("ТЕСТ 19 ПРОЙДЕНО: нову категорію додано.")


# --------------------------------------------------
# ТЕСТ 20. Заборона дублювання категорій
# --------------------------------------------------

def test_add_duplicate_category():
    print("\nТЕСТ 20. Додавання категорії з повторною назвою")

    with temporary_database():
        first_result = databas.add_category("Напої")
        second_result = databas.add_category("Напої")

        assert first_result is True
        assert second_result is False
        assert len(databas.get_categories()) == 1

        print("ТЕСТ 20 ПРОЙДЕНО: дубль категорії не створено.")


# --------------------------------------------------
# ТЕСТ 21. Видалення товару, який є в кошику
# --------------------------------------------------

def test_delete_product_removes_cart_item():
    print("\nТЕСТ 21. Видалення товару, який є в кошику")

    with temporary_database() as session_factory:
        with session_factory() as session:
            product_id, _ = create_product(session)
            session.commit()

        databas.add_to_cart(1001, product_id)
        databas.add_to_cart(2002, product_id)

        result = databas.delete_product(product_id)

        assert result is True
        assert databas.get_cart(1001) == []
        assert databas.get_cart(2002) == []
        assert databas.get_product(product_id) is None

        print("ТЕСТ 21 ПРОЙДЕНО: товар і його записи кошиків видалено.")


# --------------------------------------------------
# ТЕСТ 22. Видалення категорії та її товарів
# --------------------------------------------------

def test_delete_category_removes_products():
    print("\nТЕСТ 22. Видалення категорії разом із товарами")

    with temporary_database() as session_factory:
        with session_factory() as session:
            product_1, category_id = create_product(
                session, "Кава", 100
            )

            product_2 = databas.Product(
                name="Чай",
                description="Тестовий опис",
                price=80,
                category_id=category_id
            )

            session.add(product_2)
            session.flush()

            product_2_id = product_2.product_id
            session.commit()

        databas.add_to_cart(1001, product_1)
        databas.add_to_cart(1001, product_2_id)

        result = databas.delete_category(category_id)

        assert result is True
        assert databas.get_product(product_1) is None
        assert databas.get_product(product_2_id) is None
        assert databas.get_cart(1001) == []

        print("ТЕСТ 22 ПРОЙДЕНО: категорію, товари та записи кошика видалено.")


# --------------------------------------------------
# ТЕСТ 23. Ізоляція історії замовлень користувачів
# --------------------------------------------------

def test_user_orders_isolation():
    print("\nТЕСТ 23. Ізоляція історії замовлень користувачів")

    with temporary_database() as session_factory:
        with session_factory() as session:
            product_id, _ = create_product(session)
            session.commit()

        first_order = create_order(
            1001, product_id, "Клієнт 1"
        )

        second_order = create_order(
            2002, product_id, "Клієнт 2"
        )

        assert first_order is not None
        assert second_order is not None

        orders_1 = databas.get_user_orders(1001)
        orders_2 = databas.get_user_orders(2002)

        assert len(orders_1) == 1
        assert len(orders_2) == 1

        assert orders_1[0]["name"] == "Клієнт 1"
        assert orders_2[0]["name"] == "Клієнт 2"

        print("ТЕСТ 23 ПРОЙДЕНО: користувачі бачать лише власні замовлення.")


# --------------------------------------------------
# ТЕСТ 24. Кілька замовлень одного користувача
# --------------------------------------------------

def test_user_multiple_orders():
    print("\nТЕСТ 24. Кілька замовлень одного користувача")

    with temporary_database() as session_factory:
        with session_factory() as session:
            product_id, _ = create_product(session)
            session.commit()

        order_1 = create_order(
            1001, product_id, "Перше замовлення"
        )

        order_2 = create_order(
            1001, product_id, "Друге замовлення"
        )

        assert order_1 is not None
        assert order_2 is not None

        orders = databas.get_user_orders(1001)

        assert len(orders) == 2
        assert orders[0]["id"] > orders[1]["id"]
        assert orders[0]["name"] == "Друге замовлення"
        assert orders[1]["name"] == "Перше замовлення"

        print("ТЕСТ 24 ПРОЙДЕНО: замовлення повертаються від найновішого до найстарішого.")


# --------------------------------------------------
# ТЕСТ 25. Отримання останніх замовлень
# --------------------------------------------------

def test_get_recent_orders():
    print("\nТЕСТ 25. Отримання останніх замовлень")

    with temporary_database() as session_factory:
        with session_factory() as session:
            product_id, _ = create_product(session)
            session.commit()

        for index in range(3):
            result = create_order(
                1001,
                product_id,
                f"Клієнт {index + 1}"
            )

            assert result is not None

        recent = databas.get_recent_orders()

        assert len(recent) == 3
        assert recent[0]["id"] > recent[1]["id"] > recent[2]["id"]

        print("ТЕСТ 25 ПРОЙДЕНО: останні замовлення повертаються у правильному порядку.")


# --------------------------------------------------
# ТЕСТ 26. Обмеження кількості останніх замовлень
# --------------------------------------------------

def test_get_recent_orders_limit():
    print("\nТЕСТ 26. Обмеження кількості останніх замовлень")

    with temporary_database() as session_factory:
        with session_factory() as session:
            product_id, _ = create_product(session)
            session.commit()

        for index in range(4):
            result = create_order(
                1001,
                product_id,
                f"Клієнт {index + 1}"
            )

            assert result is not None

        recent = databas.get_recent_orders(limit=2)

        assert len(recent) == 2
        assert recent[0]["id"] > recent[1]["id"]

        print("ТЕСТ 26 ПРОЙДЕНО: параметр limit обмежує кількість результатів.")


# --------------------------------------------------
# ТЕСТ 27. Зміна статусу неіснуючого замовлення
# --------------------------------------------------

def test_update_nonexistent_order():
    print("\nТЕСТ 27. Зміна статусу неіснуючого замовлення")

    with temporary_database():
        result = databas.update_order_status(
            999999,
            "completed"
        )

        assert result is False

        print("ТЕСТ 27 ПРОЙДЕНО: неіснуюче замовлення не змінено.")


# --------------------------------------------------
# ТЕСТ 28. Скасування замовлення з іншим статусом
# --------------------------------------------------

def test_cancel_order_with_other_status():
    print("\nТЕСТ 28. Скасування замовлення з іншим статусом")

    with temporary_database() as session_factory:
        with session_factory() as session:
            product_id, _ = create_product(session)
            session.commit()

        result = create_order(1001, product_id)
        order_id = result[0]

        databas.update_order_status(
            order_id,
            "completed"
        )

        cancel_result = databas.cancel_user_order(
            order_id,
            1001
        )

        assert cancel_result is False

        orders = databas.get_user_orders(1001)

        assert orders[0]["status"] == "completed"

        print("ТЕСТ 28 ПРОЙДЕНО: завершене замовлення не можна скасувати.")


# --------------------------------------------------
# ТЕСТ 29. Незалежність товарів у різних замовленнях
# --------------------------------------------------

def test_orders_have_independent_items():
    print("\nТЕСТ 29. Незалежність товарів у різних замовленнях")

    with temporary_database() as session_factory:
        with session_factory() as session:
            product_1, _ = create_product(
                session, "Кава", 100
            )

            product_2, _ = create_product(
                session, "Чай", 50
            )

            session.commit()

        databas.add_to_cart(1001, product_1)

        first_order = databas.create_order_from_cart(
            1001,
            "Перше",
            "+380991112233",
            "Адреса 1"
        )

        databas.add_to_cart(1001, product_2)

        second_order = databas.create_order_from_cart(
            1001,
            "Друге",
            "+380991112233",
            "Адреса 2"
        )

        assert first_order is not None
        assert second_order is not None

        orders = databas.get_user_orders(1001)

        assert len(orders) == 2

        assert orders[0]["items"] == [
            ("Чай", 50.0, 1)
        ]

        assert orders[1]["items"] == [
            ("Кава", 100.0, 1)
        ]

        print("ТЕСТ 29 ПРОЙДЕНО: товари кожного замовлення зберігаються окремо.")


# --------------------------------------------------
# ТЕСТ 30. Повторне оформлення після очищення кошика
# --------------------------------------------------

def test_checkout_cannot_duplicate_order_from_empty_cart():
    print("\nТЕСТ 30. Повторне оформлення після очищення кошика")

    with temporary_database() as session_factory:
        with session_factory() as session:
            product_id, _ = create_product(session)
            session.commit()

        first_result = create_order(
            1001,
            product_id
        )

        assert first_result is not None
        assert databas.get_cart(1001) == []

        second_result = databas.create_order_from_cart(
            1001,
            "Тестовий клієнт",
            "+380991112233",
            "Тестова адреса"
        )

        assert second_result is None

        assert len(
            databas.get_user_orders(1001)
        ) == 1

        print("ТЕСТ 30 ПРОЙДЕНО: повторне оформлення порожнього кошика не створює дублікат.")


# --------------------------------------------------
# ЗАПУСК УСІХ ТЕСТІВ
# --------------------------------------------------

if __name__ == "__main__":
    test_add_category_success()
    test_add_duplicate_category()
    test_delete_product_removes_cart_item()
    test_delete_category_removes_products()
    test_user_orders_isolation()
    test_user_multiple_orders()
    test_get_recent_orders()
    test_get_recent_orders_limit()
    test_update_nonexistent_order()
    test_cancel_order_with_other_status()
    test_orders_have_independent_items()
    test_checkout_cannot_duplicate_order_from_empty_cart()