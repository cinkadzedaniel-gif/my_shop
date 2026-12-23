import os
from sqlalchemy import create_engine, Column, Integer, Float, String, ForeignKey, DateTime, func, inspect, text
from sqlalchemy.orm import relationship, declarative_base, sessionmaker

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

os.makedirs(DATA_DIR, exist_ok=True)

DB_PATH = os.path.join(DATA_DIR, "database.db")
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(DATABASE_URL, echo=False)

SessionLocal = sessionmaker(autoflush=False, autocommit=False, bind=engine)

Base = declarative_base()


class AppSetting(Base):
    __tablename__ = "app_settings"

    key = Column(String(100), primary_key=True)


class Category(Base):
    # Категорії товарів
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True)

    products = relationship("Product", back_populates="category", cascade="all, delete-orphan")


class Product(Base):
    # Модель товару
    __tablename__ = "products"

    product_id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    description = Column(String(1000), nullable=True)
    price = Column(Float, nullable=False)
    photo_id = Column(String(250), nullable=True)

    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    category = relationship("Category", back_populates="products")


class CartItem(Base):
    # Модель елемента у кошику
    __tablename__ = "cart_item"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.product_id"), nullable=False)
    quantity = Column(Integer, default=1, nullable=False)

    product = relationship("Product")


class Order(Base):
    # Модель оформленого замовлення
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    customer_name = Column(String(100), nullable=False)
    phone = Column(String, nullable=False)
    address = Column(String, nullable=False)
    total_price = Column(Float, nullable=False)
    status = Column(String(50), default="demo_received", nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    product_id = Column(Integer, nullable=True)
    product_name = Column(String(150), nullable=False)
    unit_price = Column(Float, nullable=False)
    quantity = Column(Integer, nullable=False)
    order = relationship("Order", back_populates="items")


def init_db():
    Base.metadata.create_all(bind=engine)
    # create_all не додає нові поля до вже створеної SQLite бази.
    columns = {column["name"] for column in inspect(engine).get_columns("orders")}
    if "created_at" not in columns:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE orders ADD COLUMN created_at DATETIME"))
            connection.execute(text("UPDATE orders SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL"))
    with engine.begin() as connection:
        connection.execute(text("UPDATE orders SET status = 'demo_received' WHERE status = 'paid'"))
    seed_demo_catalog()


def seed_demo_catalog():
    """Наповнює каталог прикладами для презентації бота."""
    demo_catalog = {
        "☕️ Кава": [
            ("Еспресо Бленд", "Збалансована суміш арабіки та робусти. Ноти шоколаду й горіхів. Обсмаження: середнє. Пакування 250 г.", 320),
            ("Колумбія Супремо", "100% арабіка з регіону Уїла. Смак карамелі, червоного яблука та цитрусу. Пакування 250 г.", 410),
            ("Ефіопія Сідамо", "Мита арабіка з квітковим ароматом і нотами бергамоту та персика. Пакування 250 г.", 460),
        ],
        "🫖 Чай": [
            ("Сенча Класична", "Японський зелений чай із трав’янистим ароматом та м’яким освіжальним смаком. Пакування 100 г.", 285),
            ("Ерл Грей", "Чорний цейлонський чай із натуральною олією бергамоту. Пакування 100 г.", 240),
            ("Трав’яний вечір", "Купаж ромашки, м’яти, меліси та липового цвіту. Пакування 70 г.", 215),
        ],
        "🍫 Солодощі": [
            ("Шоколад темний 72%", "Насичений темний шоколад із какао-бобів одного походження. Плитка 80 г.", 145),
            ("Мед з волоським горіхом", "Натуральний квітковий мед із добірними волоськими горіхами. Баночка 250 г.", 230),
            ("Печиво мигдальне", "Розсипчасте печиво з мигдалем і ваніллю. Упаковка 180 г.", 175),
        ],
        "🎁 Подарункові набори": [
            ("Ранкова кава", "Подарунковий набір: Еспресо Бленд 250 г, шоколад 72% і листівка. Коробка включена.", 590),
            ("Чайна пауза", "Подарунковий набір: Ерл Грей, трав’яний купаж і мед із горіхом. Коробка включена.", 620),
            ("Смаколики до кави", "Подарунковий набір: Колумбія Супремо 250 г, мигдальне печиво та шоколад. Коробка включена.", 690),
        ],
    }
    with SessionLocal() as session:
        if session.query(AppSetting).filter_by(key="demo_catalog_seeded").first():
            return
        for category_name, products in demo_catalog.items():
            category = session.query(Category).filter_by(name=category_name).first()
            if category is None:
                category = Category(name=category_name)
                session.add(category)
                session.flush()
            for name, description, price in products:
                if session.query(Product).filter_by(name=name).first() is None:
                    session.add(Product(name=name, description=description, price=price,
                                        photo_id=None, category_id=category.id))
        session.add(AppSetting(key="demo_catalog_seeded"))
        session.commit()



#Функції для адмін панелі 


def add_category(name: str) -> bool:
    #Додає нову категорію якщо операція пройшла успішно повертає True інакше False

    with SessionLocal() as session:
        existing = session.query(Category).filter(Category.name == name).first()
        if existing:
            return False
        new_category = Category(name=name)
        session.add(new_category)
        session.commit()

        return True


def add_product(name:str, description:str, price:float,photo_id:str|None, category_id: int):
    #Зберігає новий товар у базі 

    with SessionLocal() as session:
        new_product = Product(
            name=name,
            description=description,
            price=price,
            photo_id=photo_id,
            category_id=category_id
        )

        session.add(new_product)
        session.commit()



def get_categories():
    #Повертає список усіх категорій

    with SessionLocal() as session:
        return session.query(Category).all()


def get_procut_by_categories(category_id:int):
    #повераає список товарів обраної категорії

    with SessionLocal() as session:
        return session.query(Product).filter(Product.category_id == category_id).all()


def get_product(product_id:int):
    #Повертає один товар за його айді

    with SessionLocal() as session:
        return session.query(Product).filter(Product.product_id == product_id).first()


def delete_category(category_id: int) -> bool:
    """Видаляє категорію та всі її товари за ID."""
    with SessionLocal() as session:
        category = session.query(Category).filter(Category.id == category_id).first()
        if not category:
            return False
        product_ids = [product.product_id for product in category.products]
        if product_ids:
            session.query(CartItem).filter(CartItem.product_id.in_(product_ids)).delete(synchronize_session=False)
        session.delete(category)
        session.commit()
        return True


def delete_product(product_id: int) -> bool:
    """Видаляє конкретний товар за його product_id."""
    with SessionLocal() as session:
        product = session.query(Product).filter(Product.product_id == product_id).first()
        if not product:
            return False
        session.query(CartItem).filter(CartItem.product_id == product_id).delete(synchronize_session=False)
        session.delete(product)
        session.commit()
        return True


# Демо-кошик та оформлення замовлень (без платіжної інтеграції)
def add_to_cart(user_id: int, product_id: int) -> bool:
    with SessionLocal() as session:
        product = session.query(Product).filter(Product.product_id == product_id).first()
        if not product:
            return False
        item = session.query(CartItem).filter_by(user_id=user_id, product_id=product_id).first()
        if item:
            item.quantity += 1
        else:
            session.add(CartItem(user_id=user_id, product_id=product_id, quantity=1))
        session.commit()
        return True


def get_cart(user_id: int):
    with SessionLocal() as session:
        rows = session.query(CartItem, Product).join(Product).filter(CartItem.user_id == user_id).all()
        return [(item.id, item.product_id, product.name, product.price, item.quantity) for item, product in rows]


def change_cart_quantity(user_id: int, product_id: int, delta: int) -> bool:
    with SessionLocal() as session:
        item = session.query(CartItem).filter_by(user_id=user_id, product_id=product_id).first()
        if not item:
            return False
        item.quantity += delta
        if item.quantity <= 0:
            session.delete(item)
        session.commit()
        return True


def clear_cart(user_id: int) -> None:
    with SessionLocal() as session:
        session.query(CartItem).filter_by(user_id=user_id).delete()
        session.commit()


def create_order_from_cart(user_id: int, customer_name: str, phone: str, address: str):
    with SessionLocal() as session:
        rows = session.query(CartItem, Product).join(Product).filter(CartItem.user_id == user_id).all()
        if not rows:
            return None
        total = sum(product.price * item.quantity for item, product in rows)
        order = Order(user_id=user_id, customer_name=customer_name, phone=phone,
                      address=address, total_price=total, status="demo_received")
        session.add(order)
        session.flush()
        for item, product in rows:
            order.items.append(OrderItem(product_id=product.product_id, product_name=product.name,
                                         unit_price=product.price, quantity=item.quantity))
            session.delete(item)
        session.commit()
        return order.id, total


def get_user_orders(user_id: int):
    with SessionLocal() as session:
        orders = session.query(Order).filter_by(user_id=user_id).order_by(Order.id.desc()).all()
        return [{"id": o.id, "name": o.customer_name, "phone": o.phone, "address": o.address,
                 "total": o.total_price, "status": o.status, "created_at": o.created_at,
                 "items": [(i.product_name, i.unit_price, i.quantity) for i in o.items]} for o in orders]


def cancel_user_order(order_id: int, user_id: int) -> bool:
    with SessionLocal() as session:
        order = session.query(Order).filter_by(
            id=order_id,
            user_id=user_id,
            status="demo_received"
        ).first()

        if not order:
            return False

        order.status = "cancelled"
        session.commit()
        return True

def get_recent_orders(limit: int = 20):
    with SessionLocal() as session:
        orders = session.query(Order).order_by(Order.id.desc()).limit(limit).all()
        return [{"id": o.id, "user_id": o.user_id, "name": o.customer_name, "phone": o.phone,
                 "address": o.address, "total": o.total_price, "status": o.status,
                 "items": [(i.product_name, i.unit_price, i.quantity) for i in o.items]} for o in orders]


def update_order_status(order_id: int, status: str) -> bool:
    with SessionLocal() as session:
        order = session.query(Order).filter_by(id=order_id).first()
        if not order:
            return False
        order.status = status
        session.commit()
        return True



