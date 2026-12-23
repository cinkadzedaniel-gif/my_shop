
import os
import tempfile
import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Додаємо кореневу папку проєкту до шляху пошуку модулів
sys.path.insert(
    0,
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

import databas


def test_add_nonexistent_product():
    print("\nТЕСТ 1. Додавання неіснуючого товару")

    original_session = databas.SessionLocal

    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = os.path.join(temp_dir, "test.db")

        test_engine = create_engine(f"sqlite:///{db_path}")

        TestSession = sessionmaker(
            bind=test_engine,
            autoflush=False,
            autocommit=False
        )

        try:
            databas.Base.metadata.create_all(bind=test_engine)
            databas.SessionLocal = TestSession

            user_id = 1001
            nonexistent_product_id = 999999

            # Спробуємо додати товар, якого немає в базі
            result = databas.add_to_cart(
                user_id,
                nonexistent_product_id
            )

            assert result is False, "Функція повинна повернути False"

            # Перевіряємо, що кошик залишився порожнім
            cart = databas.get_cart(user_id)

            assert len(cart) == 0, "Кошик повинен залишитися порожнім"

            # Додаткова перевірка безпосередньо в таблиці
            with TestSession() as session:
                count = session.query(databas.CartItem).filter_by(
                    user_id=user_id
                ).count()

            assert count == 0, "У базі не повинно бути запису кошика"

            print("ТЕСТ 1 ПРОЙДЕНО: неіснуючий товар не додано.")

        finally:
            databas.SessionLocal = original_session
            test_engine.dispose()


def test_delete_nonexistent_product():
    print("\nТЕСТ 2. Видалення неіснуючого товару")

    result = databas.delete_product(999999)

    assert result is False, "Має повернутися False"

    print("ТЕСТ 2 ПРОЙДЕНО: неіснуючий товар не видалено.")


def test_delete_nonexistent_category():
    print("\nТЕСТ 3. Видалення неіснуючої категорії")

    result = databas.delete_category(999999)

    assert result is False, "Має повернутися False"

    print("ТЕСТ 3 ПРОЙДЕНО: неіснуючу категорію не видалено.")


def test_cart_quantity_zero():
    print("\nТЕСТ 4. Зменшення кількості до нуля")

    original_session = databas.SessionLocal

    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = os.path.join(temp_dir, "test.db")
        test_engine = create_engine(f"sqlite:///{db_path}")

        TestSession = sessionmaker(
            bind=test_engine,
            autoflush=False,
            autocommit=False
        )

        try:
            databas.Base.metadata.create_all(bind=test_engine)
            databas.SessionLocal = TestSession

            user_id = 1001

            with TestSession() as session:
                category = databas.Category(name="Тестова категорія")
                session.add(category)
                session.flush()

                product = databas.Product(
                    name="Тестовий товар",
                    price=100,
                    category_id=category.id
                )
                session.add(product)
                session.flush()

                product_id = product.product_id

                session.add(databas.CartItem(
                    user_id=user_id,
                    product_id=product_id,
                    quantity=1
                ))

                session.commit()

            result = databas.change_cart_quantity(
                user_id,
                product_id,
                -1
            )

            assert result is True
            assert len(databas.get_cart(user_id)) == 0

            print("ТЕСТ 4 ПРОЙДЕНО: товар видалено після зменшення кількості до нуля.")

        finally:
            databas.SessionLocal = original_session
            test_engine.dispose()


def test_cart_quantity_negative():
    print("\nТЕСТ 5. Від'ємна кількість після зміни")

    original_session = databas.SessionLocal

    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = os.path.join(temp_dir, "test.db")
        test_engine = create_engine(f"sqlite:///{db_path}")

        TestSession = sessionmaker(
            bind=test_engine,
            autoflush=False,
            autocommit=False
        )

        try:
            databas.Base.metadata.create_all(bind=test_engine)
            databas.SessionLocal = TestSession

            user_id = 1001

            with TestSession() as session:
                category = databas.Category(name="Тестова категорія")
                session.add(category)
                session.flush()

                product = databas.Product(
                    name="Тестовий товар",
                    price=100,
                    category_id=category.id
                )
                session.add(product)
                session.flush()

                product_id = product.product_id

                session.add(databas.CartItem(
                    user_id=user_id,
                    product_id=product_id,
                    quantity=3
                ))
                session.commit()

            result = databas.change_cart_quantity(
                user_id,
                product_id,
                -5
            )

            assert result is True
            assert len(databas.get_cart(user_id)) == 0

            print("ТЕСТ 5 ПРОЙДЕНО: товар видалено, від'ємна кількість не збережена.")

        finally:
            databas.SessionLocal = original_session
            test_engine.dispose()


def test_change_nonexistent_cart_item():
    print("\nТЕСТ 6. Зміна кількості неіснуючого товару")

    original_session = databas.SessionLocal

    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = os.path.join(temp_dir, "test.db")
        test_engine = create_engine(f"sqlite:///{db_path}")

        TestSession = sessionmaker(
            bind=test_engine,
            autoflush=False,
            autocommit=False
        )

        try:
            databas.Base.metadata.create_all(bind=test_engine)
            databas.SessionLocal = TestSession

            result = databas.change_cart_quantity(
                1001,
                999999,
                1
            )

            assert result is False
            assert len(databas.get_cart(1001)) == 0

            print("ТЕСТ 6 ПРОЙДЕНО: неіснуючий товар не змінено.")

        finally:
            databas.SessionLocal = original_session
            test_engine.dispose()


def test_clear_empty_cart():
    print("\nТЕСТ 7. Повторне очищення порожнього кошика")

    original_session = databas.SessionLocal

    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = os.path.join(temp_dir, "test.db")
        test_engine = create_engine(f"sqlite:///{db_path}")

        TestSession = sessionmaker(
            bind=test_engine,
            autoflush=False,
            autocommit=False
        )

        try:
            databas.Base.metadata.create_all(bind=test_engine)
            databas.SessionLocal = TestSession

            user_id = 1001

            databas.clear_cart(user_id)
            databas.clear_cart(user_id)

            assert databas.get_cart(user_id) == []

            print("ТЕСТ 7 ПРОЙДЕНО: повторне очищення не викликає помилок.")

        finally:
            databas.SessionLocal = original_session
            test_engine.dispose()


def test_clear_cart_isolation():
    print("\nТЕСТ 8. Ізоляція кошиків користувачів")

    original_session = databas.SessionLocal

    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = os.path.join(temp_dir, "test.db")
        test_engine = create_engine(f"sqlite:///{db_path}")

        TestSession = sessionmaker(
            bind=test_engine,
            autoflush=False,
            autocommit=False
        )

        try:
            databas.Base.metadata.create_all(bind=test_engine)
            databas.SessionLocal = TestSession

            # Створюємо категорію та товар
            with TestSession() as session:
                category = databas.Category(name="Тестова категорія")
                session.add(category)
                session.flush()

                product = databas.Product(
                    name="Тестовий товар",
                    description="Товар для перевірки",
                    price=100.0,
                    category_id=category.id
                )

                session.add(product)
                session.commit()

                product_id = product.product_id

            # Додаємо товар у кошики двох користувачів
            databas.add_to_cart(1001, product_id)
            databas.add_to_cart(2002, product_id)

            # Очищаємо кошик першого користувача
            databas.clear_cart(1001)

            # Перевіряємо результати
            cart_1 = databas.get_cart(1001)
            cart_2 = databas.get_cart(2002)

            assert cart_1 == [], "Кошик першого користувача не очищено!"
            assert len(cart_2) == 1, "Товар другого користувача було видалено!"

            print(
                "ТЕСТ 8 ПРОЙДЕНО: очищення кошика одного користувача "
                "не вплинуло на кошик іншого."
            )

        finally:
            databas.SessionLocal = original_session
            test_engine.dispose()


from contextlib import contextmanager


@contextmanager
def temporary_database():
    """Створює тимчасову БД для тесту та відновлює основне підключення."""
    original_session = databas.SessionLocal

    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = os.path.join(temp_dir, "test.db")
        test_engine = create_engine(f"sqlite:///{db_path}")

        TestSession = sessionmaker(
            bind=test_engine,
            autoflush=False,
            autocommit=False
        )

        try:
            databas.Base.metadata.create_all(bind=test_engine)
            databas.SessionLocal = TestSession
            yield TestSession
        finally:
            databas.SessionLocal = original_session
            test_engine.dispose()


def create_test_product(session, name="Тестовий товар", price=100.0):
    """Створює тестову категорію та товар."""
    category = databas.Category(name=f"Категорія {name}")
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

    return product.product_id


# --------------------------------------------------
# ТЕСТ 9. Повторне додавання одного товару
# --------------------------------------------------

def test_add_same_product_twice():
    print("\nТЕСТ 9. Повторне додавання одного товару")

    with temporary_database() as TestSession:
        with TestSession() as session:
            product_id = create_test_product(session)
            session.commit()

        databas.add_to_cart(1001, product_id)
        databas.add_to_cart(1001, product_id)

        cart = databas.get_cart(1001)

        assert len(cart) == 1, "Має бути лише один запис товару"
        assert cart[0][4] == 2, "Кількість товару повинна дорівнювати 2"

        print("ТЕСТ 9 ПРОЙДЕНО: повторне додавання збільшує кількість товару.")


# --------------------------------------------------
# ТЕСТ 10. Кошик із кількома різними товарами
# --------------------------------------------------

def test_cart_multiple_products():
    print("\nТЕСТ 10. Кошик із кількома товарами")

    with temporary_database() as TestSession:
        with TestSession() as session:
            product_1 = create_test_product(session, "Кава", 100)
            product_2 = create_test_product(session, "Чай", 80)
            session.commit()

        databas.add_to_cart(1001, product_1)
        databas.add_to_cart(1001, product_2)

        cart = databas.get_cart(1001)

        assert len(cart) == 2, "У кошику повинно бути два товари"

        product_ids = [item[1] for item in cart]

        assert product_1 in product_ids
        assert product_2 in product_ids

        print("ТЕСТ 10 ПРОЙДЕНО: кошик правильно зберігає різні товари.")


# --------------------------------------------------
# ТЕСТ 11. Оформлення замовлення з порожнього кошика
# --------------------------------------------------

def test_order_from_empty_cart():
    print("\nТЕСТ 11. Оформлення замовлення з порожнього кошика")

    with temporary_database():
        result = databas.create_order_from_cart(
            1001,
            "Тестовий клієнт",
            "+380000000000",
            "Тестова адреса"
        )

        assert result is None, "Замовлення не повинно створюватися"

        assert databas.get_user_orders(1001) == []

        print("ТЕСТ 11 ПРОЙДЕНО: порожній кошик не створює замовлення.")


# --------------------------------------------------
# ТЕСТ 12. Успішне створення замовлення
# --------------------------------------------------

def test_create_order_and_clear_cart():
    print("\nТЕСТ 12. Створення замовлення та очищення кошика")

    with temporary_database() as TestSession:
        with TestSession() as session:
            product_id = create_test_product(session, "Кава", 100)
            session.commit()

        databas.add_to_cart(1001, product_id)
        databas.add_to_cart(1001, product_id)

        result = databas.create_order_from_cart(
            1001,
            "Іван",
            "+380991112233",
            "Київ"
        )

        assert result is not None, "Замовлення повинно створитися"

        order_id, total = result

        assert order_id > 0
        assert total == 200

        assert databas.get_cart(1001) == [], "Кошик повинен очиститися"

        orders = databas.get_user_orders(1001)

        assert len(orders) == 1
        assert orders[0]["name"] == "Іван"
        assert orders[0]["phone"] == "+380991112233"
        assert orders[0]["address"] == "Київ"

        print("ТЕСТ 12 ПРОЙДЕНО: замовлення створено, кошик очищено.")


# --------------------------------------------------
# ТЕСТ 13. Правильність розрахунку суми
# --------------------------------------------------

def test_order_total_price():
    print("\nТЕСТ 13. Правильність суми замовлення")

    with temporary_database() as TestSession:
        with TestSession() as session:
            product_1 = create_test_product(session, "Кава", 100)
            product_2 = create_test_product(session, "Чай", 50)
            session.commit()

        # 2 товари по 100 грн
        databas.add_to_cart(1001, product_1)
        databas.add_to_cart(1001, product_1)

        # 1 товар за 50 грн
        databas.add_to_cart(1001, product_2)

        result = databas.create_order_from_cart(
            1001,
            "Іван",
            "+380991112233",
            "Київ"
        )

        assert result is not None

        order_id, total = result

        assert total == 250, f"Очікувана сума 250, отримано {total}"

        print("ТЕСТ 13 ПРОЙДЕНО: сума замовлення розрахована правильно.")


# --------------------------------------------------
# ТЕСТ 14. Збереження товарів у замовленні
# після видалення товару з каталогу
# --------------------------------------------------

def test_order_items_after_product_deletion():
    print("\nТЕСТ 14. Збереження замовлення після видалення товару")

    with temporary_database():
        with databas.SessionLocal() as session:
            product_id = create_test_product(
                session,
                "Кава для замовлення",
                120
            )
            session.commit()

        databas.add_to_cart(1001, product_id)

        result = databas.create_order_from_cart(
            1001,
            "Іван",
            "+380991112233",
            "Київ"
        )

        assert result is not None

        databas.delete_product(product_id)

        orders = databas.get_user_orders(1001)

        assert len(orders) == 1
        assert len(orders[0]["items"]) == 1

        item = orders[0]["items"][0]

        assert item[0] == "Кава для замовлення"
        assert item[1] == 120
        assert item[2] == 1

        print(
            "ТЕСТ 14 ПРОЙДЕНО: інформація про товар "
            "залишилася в історії замовлення."
        )


# --------------------------------------------------
# ТЕСТ 15. Заборона скасування чужого замовлення
# --------------------------------------------------

def test_cancel_foreign_order():
    print("\nТЕСТ 15. Заборона скасування чужого замовлення")

    with temporary_database() as TestSession:
        with TestSession() as session:
            product_id = create_test_product(session)
            session.commit()

        databas.add_to_cart(1001, product_id)

        result = databas.create_order_from_cart(
            1001,
            "Іван",
            "+380991112233",
            "Київ"
        )

        order_id = result[0]

        # Інший користувач намагається скасувати замовлення
        cancel_result = databas.cancel_user_order(order_id, 2002)

        assert cancel_result is False

        orders = databas.get_user_orders(1001)

        assert orders[0]["status"] == "demo_received"

        print("ТЕСТ 15 ПРОЙДЕНО: користувач не може скасувати чуже замовлення.")


# --------------------------------------------------
# ТЕСТ 16. Успішне скасування власного замовлення
# --------------------------------------------------

def test_cancel_own_order():
    print("\nТЕСТ 16. Скасування власного замовлення")

    with temporary_database():
        with databas.SessionLocal() as session:
            product_id = create_test_product(session)
            session.commit()

        databas.add_to_cart(1001, product_id)

        result = databas.create_order_from_cart(
            1001,
            "Іван",
            "+380991112233",
            "Київ"
        )

        order_id = result[0]

        cancel_result = databas.cancel_user_order(order_id, 1001)

        assert cancel_result is True

        orders = databas.get_user_orders(1001)

        assert orders[0]["status"] == "cancelled"

        print("ТЕСТ 16 ПРОЙДЕНО: власне замовлення успішно скасовано.")


# --------------------------------------------------
# ТЕСТ 17. Повторне скасування замовлення
# --------------------------------------------------

def test_cancel_order_twice():
    print("\nТЕСТ 17. Повторне скасування замовлення")

    with temporary_database():
        with databas.SessionLocal() as session:
            product_id = create_test_product(session)
            session.commit()

        databas.add_to_cart(1001, product_id)

        result = databas.create_order_from_cart(
            1001,
            "Іван",
            "+380991112233",
            "Київ"
        )

        order_id = result[0]

        first_result = databas.cancel_user_order(order_id, 1001)
        second_result = databas.cancel_user_order(order_id, 1001)

        assert first_result is True
        assert second_result is False

        print("ТЕСТ 17 ПРОЙДЕНО: повторно скасувати замовлення не можна.")


# --------------------------------------------------
# ТЕСТ 18. Зміна статусу замовлення
# --------------------------------------------------

def test_update_order_status():
    print("\nТЕСТ 18. Зміна статусу замовлення")

    with temporary_database() as TestSession:
        with TestSession() as session:
            product_id = create_test_product(session)
            session.commit()

        databas.add_to_cart(1001, product_id)

        result = databas.create_order_from_cart(
            1001,
            "Іван",
            "+380991112233",
            "Київ"
        )

        order_id = result[0]

        # Змінюємо статус на виконане замовлення
        update_result = databas.update_order_status(
            order_id,
            "completed"
        )

        assert update_result is True

        orders = databas.get_user_orders(1001)

        assert orders[0]["status"] == "completed"

        # Перевіряємо неіснуюче замовлення
        nonexistent_result = databas.update_order_status(
            999999,
            "completed"
        )

        assert nonexistent_result is False

        print("ТЕСТ 18 ПРОЙДЕНО: статус змінюється, неіснуюче замовлення не змінюється.")

if __name__ == "__main__":
    test_add_nonexistent_product()
    test_delete_nonexistent_product()
    test_delete_nonexistent_category()
    test_cart_quantity_zero()
    test_cart_quantity_negative()
    test_change_nonexistent_cart_item()
    test_clear_empty_cart()
    test_clear_cart_isolation()

    # Тести 9–18
    test_add_same_product_twice()
    test_cart_multiple_products()
    test_order_from_empty_cart()
    test_create_order_and_clear_cart()
    test_order_total_price()
    test_order_items_after_product_deletion()
    test_cancel_foreign_order()
    test_cancel_own_order()
    test_cancel_order_twice()
    test_update_order_status()