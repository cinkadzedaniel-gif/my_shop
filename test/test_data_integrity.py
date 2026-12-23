import os
import sys
import tempfile

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


# Дозволяє запускати файл командою:
# python3 test/test_data_integrity.py

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import databas


def run_tests():
    original_session_local = databas.SessionLocal

    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = os.path.join(
            temp_dir,
            "test_data_integrity.db"
        )

        test_engine = create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False},
        )

        TestSessionLocal = sessionmaker(
            bind=test_engine,
            autoflush=False,
            autocommit=False,
        )

        try:
            # Підключаємо тимчасову тестову базу
            databas.SessionLocal = TestSessionLocal

            databas.Base.metadata.create_all(bind=test_engine)

            # ==========================================
            # ПІДГОТОВКА ТЕСТОВИХ ДАНИХ
            # ==========================================

            with TestSessionLocal() as session:
                category1 = databas.Category(name="Напої")
                category2 = databas.Category(name="Чай")

                session.add_all([
                    category1,
                    category2
                ])

                session.flush()

                product1 = databas.Product(
                    name="Еспресо",
                    description="Тестовий товар",
                    price=100,
                    category_id=category1.id,
                )

                product3 = databas.Product(
                    name="Зелений чай",
                    description="Тестовий товар",
                    price=80,
                    category_id=category2.id,
                )

                session.add_all([
                    product1,
                    product3
                ])

                session.flush()

                product1_id = product1.product_id
                product3_id = product3.product_id
                category2_id = category2.id

                # ВАЖЛИВО: зберігаємо тестові дані
                session.commit()

            # ==========================================
            # ТЕСТ 1. ВИДАЛЕННЯ ТОВАРУ
            # ==========================================

            print("\nТЕСТ 1. Видалення товару")

            # Перший користувач додає товар двічі
            databas.add_to_cart(1001, product1_id)
            databas.add_to_cart(1001, product1_id)

            # Створюємо замовлення
            order_result = databas.create_order_from_cart(
                1001,
                "Тестовий покупець",
                "+380991112233",
                "Тестова адреса",
            )

            assert order_result is not None, (
                "Не вдалося створити перше замовлення"
            )

            # Другий користувач додає цей товар у кошик
            databas.add_to_cart(1002, product1_id)

            # Видаляємо товар
            assert databas.delete_product(product1_id) is True

            # Перевіряємо історію першого користувача
            user1_orders = databas.get_user_orders(1001)

            assert len(user1_orders) == 1, (
                "Історія замовлення зникла після видалення товару"
            )

            assert user1_orders[0]["items"] == [
                ("Еспресо", 100, 2)
            ], (
                f"Дані товару в історії змінилися: "
                f"{user1_orders[0]['items']}"
            )

            # Перевіряємо кошик другого користувача
            user2_cart = databas.get_cart(1002)

            assert not user2_cart, (
                "Товар залишився в кошику після видалення"
            )

            print(
                "ТЕСТ 1 ПРОЙДЕНО: історія замовлення збережена, "
                "кошик очищений."
            )

            # ==========================================
            # ТЕСТ 2. ВИДАЛЕННЯ КАТЕГОРІЇ
            # ==========================================

            print("\nТЕСТ 2. Видалення категорії")

            # Перший користувач додає зелений чай
            databas.add_to_cart(2001, product3_id)

            # Створюємо замовлення
            order_result = databas.create_order_from_cart(
                2001,
                "Інший покупець",
                "+380991112244",
                "Інша тестова адреса",
            )

            assert order_result is not None, (
                "Не вдалося створити друге замовлення"
            )

            # Другий користувач додає товар цієї категорії
            databas.add_to_cart(2002, product3_id)

            # Видаляємо категорію
            assert databas.delete_category(category2_id) is True

            # Перевіряємо історію замовлень
            user3_orders = databas.get_user_orders(2001)

            assert len(user3_orders) == 1, (
                "Історія замовлення зникла після видалення категорії"
            )

            assert user3_orders[0]["items"] == [
                ("Зелений чай", 80, 1)
            ], (
                f"Дані товару в історії змінилися: "
                f"{user3_orders[0]['items']}"
            )

            # Перевіряємо очищення кошика
            user4_cart = databas.get_cart(2002)

            assert not user4_cart, (
                "Товар залишився в кошику після видалення категорії"
            )

            print(
                "ТЕСТ 2 ПРОЙДЕНО: історія замовлення збережена, "
                "кошик очищений."
            )

            print("\nУсі тести цілісності даних пройдено!")

        finally:
            # Повертаємо початкове підключення
            databas.SessionLocal = original_session_local

            test_engine.dispose()


if __name__ == "__main__":
    run_tests()