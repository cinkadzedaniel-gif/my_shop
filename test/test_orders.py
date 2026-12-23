
import databas

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


# ==========================================
# 1. Створення ізольованої тестової бази
# ==========================================

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)

databas.Base.metadata.create_all(bind=test_engine)


# Тимчасово підміняємо сесії робочого модуля
databas.SessionLocal = TestSessionLocal


# ==========================================
# 2. Створення тестових даних
# ==========================================

def create_test_data():
    """Створює тестову категорію, товари та кошики."""

    with databas.SessionLocal() as session:

        category = databas.Category(
            name="Test Category"
        )

        session.add(category)
        session.flush()

        product_1 = databas.Product(
            name="Test Product 1",
            description="First test product",
            price=100,
            category_id=category.id
        )

        product_2 = databas.Product(
            name="Test Product 2",
            description="Second test product",
            price=200,
            category_id=category.id
        )

        session.add_all([product_1, product_2])
        session.flush()

        cart_1 = databas.CartItem(
            user_id=100,
            product_id=product_1.product_id,
            quantity=2
        )

        cart_2 = databas.CartItem(
            user_id=200,
            product_id=product_2.product_id,
            quantity=3
        )

        session.add_all([cart_1, cart_2])
        session.commit()


# ==========================================
# 3. Допоміжна перевірка кошика
# ==========================================

def get_cart_count(user_id):
    with databas.SessionLocal() as session:
        return session.query(databas.CartItem).filter_by(
            user_id=user_id
        ).count()


# ==========================================
# 4. Тестування оформлення замовлень
# ==========================================

def run_tests():

    print("\n========== ТЕСТУВАННЯ ЗАМОВЛЕНЬ ==========\n")

    create_test_data()

    # Тест 1. Оформлення першого замовлення

    result_1 = databas.create_order_from_cart(
        user_id=100,
        customer_name="Test User 1",
        phone="+380991111111",
        address="Test Address 1"
    )

    assert result_1 is not None
    order_id_1, total_1 = result_1

    assert total_1 == 200

    print("✅ Тест 1: Перше замовлення створено правильно")

    # Тест 2. Оформлення другого замовлення

    result_2 = databas.create_order_from_cart(
        user_id=200,
        customer_name="Test User 2",
        phone="+380992222222",
        address="Test Address 2"
    )

    assert result_2 is not None
    order_id_2, total_2 = result_2

    assert total_2 == 600

    print("✅ Тест 2: Друге замовлення створено правильно")

    # Тест 3. Перевірка незалежності замовлень

    assert order_id_1 != order_id_2

    with databas.SessionLocal() as session:

        order_1 = session.get(databas.Order, order_id_1)
        order_2 = session.get(databas.Order, order_id_2)

        assert order_1.user_id == 100
        assert order_2.user_id == 200

        assert order_1.total_price == 200
        assert order_2.total_price == 600

        assert order_1.status == "demo_received"
        assert order_2.status == "demo_received"

    print("✅ Тест 3: Замовлення користувачів незалежні")

    # Тест 4. Перевірка очищення кошиків

    assert get_cart_count(100) == 0
    assert get_cart_count(200) == 0

    print("✅ Тест 4: Кошики очищені після оформлення")

    # Тест 5. Оформлення порожнього кошика

    empty_result = databas.create_order_from_cart(
        user_id=300,
        customer_name="Empty User",
        phone="+380993333333",
        address="Test Address 3"
    )

    assert empty_result is None

    print("✅ Тест 5: Порожній кошик не оформлюється")

    # Тест 6. Перевірка збереження товарів у замовленнях

    with databas.SessionLocal() as session:

        order_1 = session.get(databas.Order, order_id_1)
        order_2 = session.get(databas.Order, order_id_2)

        assert len(order_1.items) == 1
        assert len(order_2.items) == 1

        item_1 = order_1.items[0]
        item_2 = order_2.items[0]

        assert item_1.product_name == "Test Product 1"
        assert item_1.unit_price == 100
        assert item_1.quantity == 2

        assert item_2.product_name == "Test Product 2"
        assert item_2.unit_price == 200
        assert item_2.quantity == 3

    print("✅ Тест 6: Товари та їхні дані збережені правильно")

    print("\n========== УСІ ТЕСТИ ПРОЙДЕНО ==========\n")


# ==========================================
# 5. Запуск тестів
# ==========================================

if __name__ == "__main__":
    try:
        run_tests()
    finally:
        test_engine.dispose()
