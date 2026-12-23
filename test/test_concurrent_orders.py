
import os
import sys
import tempfile
import threading

# Додаємо кореневу папку проєкту до шляху пошуку модулів
sys.path.insert(
    0,
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

import databas
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


# ==========================================
# 1. Окрема тимчасова SQLite база
# ==========================================

temp_dir = tempfile.TemporaryDirectory()
db_path = os.path.join(temp_dir.name, "concurrent_test.db")

test_engine = create_engine(
    f"sqlite:///{db_path}",
    connect_args={
        "check_same_thread": False,
        "timeout": 15
    }
)

TestSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)

# Зберігаємо оригінальну фабрику сесій
original_session_local = databas.SessionLocal

# Підміняємо її тестовою
databas.SessionLocal = TestSessionLocal

databas.Base.metadata.create_all(bind=test_engine)


# ==========================================
# 2. Підготовка тестових даних
# ==========================================

def create_test_data():

    with TestSessionLocal() as session:

        category = databas.Category(
            name="Concurrent Test Category"
        )

        session.add(category)
        session.flush()

        product_1 = databas.Product(
            name="Product User 1",
            price=100,
            category_id=category.id
        )

        product_2 = databas.Product(
            name="Product User 2",
            price=200,
            category_id=category.id
        )

        session.add_all([product_1, product_2])
        session.flush()

        cart_1 = databas.CartItem(
            user_id=1001,
            product_id=product_1.product_id,
            quantity=2
        )

        cart_2 = databas.CartItem(
            user_id=2002,
            product_id=product_2.product_id,
            quantity=3
        )

        session.add_all([cart_1, cart_2])
        session.commit()


# ==========================================
# 3. Одночасне оформлення замовлень
# ==========================================

def checkout_user(user_id, name, phone, address, barrier):

    # Обидва потоки чекають один на одного
    barrier.wait()

    return databas.create_order_from_cart(
        user_id=user_id,
        customer_name=name,
        phone=phone,
        address=address
    )


# ==========================================
# 4. Перевірка результатів
# ==========================================

def verify_results(result_1, result_2):

    order_id_1, total_1 = result_1
    order_id_2, total_2 = result_2

    assert order_id_1 != order_id_2
    assert total_1 == 200
    assert total_2 == 600

    with TestSessionLocal() as session:

        order_1 = session.get(databas.Order, order_id_1)
        order_2 = session.get(databas.Order, order_id_2)

        assert order_1 is not None
        assert order_2 is not None

        assert order_1.user_id == 1001
        assert order_2.user_id == 2002

        assert order_1.total_price == 200
        assert order_2.total_price == 600

        assert len(order_1.items) == 1
        assert len(order_2.items) == 1

        assert order_1.items[0].product_name == "Product User 1"
        assert order_1.items[0].quantity == 2

        assert order_2.items[0].product_name == "Product User 2"
        assert order_2.items[0].quantity == 3

        cart_1 = session.query(databas.CartItem).filter_by(
            user_id=1001
        ).count()

        cart_2 = session.query(databas.CartItem).filter_by(
            user_id=2002
        ).count()

        assert cart_1 == 0
        assert cart_2 == 0


# ==========================================
# 5. Запуск тесту
# ==========================================

def run_test():

    print("\n========== КОНКУРЕНТНЕ ОФОРМЛЕННЯ ==========\n")

    create_test_data()

    barrier = threading.Barrier(2)

    with ThreadPoolExecutor(max_workers=2) as executor:

        future_1 = executor.submit(
            checkout_user,
            1001,
            "User 1",
            "+380991111111",
            "Address 1",
            barrier
        )

        future_2 = executor.submit(
            checkout_user,
            2002,
            "User 2",
            "+380992222222",
            "Address 2",
            barrier
        )

        result_1 = future_1.result()
        result_2 = future_2.result()

    assert result_1 is not None
    assert result_2 is not None

    print("✅ Обидва користувачі оформили замовлення")

    verify_results(result_1, result_2)

    print("✅ Замовлення мають різні ID")
    print("✅ Суми замовлень правильні")
    print("✅ Дані користувачів не переплутані")
    print("✅ Товари збережені правильно")
    print("✅ Обидва кошики очищені")

    print("\n========== ТЕСТ ПРОЙДЕНО ==========\n")


if __name__ == "__main__":

    try:
        run_test()

    except Exception as error:
        print("\n❌ ТЕСТ НЕ ПРОЙДЕНО")
        print(f"Причина: {type(error).__name__}: {error}")

    finally:
        databas.SessionLocal = original_session_local
        test_engine.dispose()
        temp_dir.cleanup()
