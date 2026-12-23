
import databas

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


# Окрема тестова база в оперативній пам'яті
test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

# Створюємо таблиці для тестів
databas.Base.metadata.create_all(bind=test_engine)

# Тимчасово підміняємо сесію на тестову
databas.SessionLocal = sessionmaker(
    autoflush=False,
    autocommit=False,
    bind=test_engine
)


def create_test_orders():
    """Створює тестові замовлення."""

    with databas.SessionLocal() as session:
        orders = [
            databas.Order(
                user_id=100,
                customer_name="Test User",
                phone="000000000",
                address="Test address",
                total_price=100,
                status="demo_received"
            ),
            databas.Order(
                user_id=200,
                customer_name="Another User",
                phone="000000000",
                address="Test address",
                total_price=200,
                status="demo_received"
            ),
            databas.Order(
                user_id=100,
                customer_name="Test User",
                phone="000000000",
                address="Test address",
                total_price=300,
                status="processing"
            )
        ]

        session.add_all(orders)
        session.commit()

        return [order.id for order in orders]


def run_tests():
    order_1, order_2, order_3 = create_test_orders()

    print("\n========== ТЕСТУВАННЯ СКАСУВАННЯ ==========\n")

    # ТЕСТ 1: Звичайне скасування
    result = databas.cancel_user_order(order_1, 100)

    assert result is True
    print("✅ Тест 1: Активне замовлення успішно скасоване")

    # ТЕСТ 2: Повторне скасування
    result = databas.cancel_user_order(order_1, 100)

    assert result is False
    print("✅ Тест 2: Повторне скасування відхилене")

    # ТЕСТ 3: Неіснуюче замовлення
    result = databas.cancel_user_order(999999, 100)

    assert result is False
    print("✅ Тест 3: Неіснуюче замовлення відхилене")

    # ТЕСТ 4: Спроба скасувати чуже замовлення
    result = databas.cancel_user_order(order_2, 100)

    assert result is False
    print("✅ Тест 4: Скасування чужого замовлення відхилене")

    # ТЕСТ 5: Перевірка, що чуже замовлення залишилося активним
    with databas.SessionLocal() as session:
        order = session.query(databas.Order).filter_by(id=order_2).first()

        assert order.status == "demo_received"

    print("✅ Тест 5: Чуже замовлення не змінило статус")

    # ТЕСТ 6: Скасування замовлення в обробці
    result = databas.cancel_user_order(order_3, 100)

    assert result is False
    print("✅ Тест 6: Замовлення в обробці не можна скасувати")

    print("\n========== УСІ ТЕСТИ ПРОЙДЕНО ==========")


if __name__ == "__main__":
    try:
        run_tests()
    finally:
        test_engine.dispose()
