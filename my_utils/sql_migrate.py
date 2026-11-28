import os
import django
import uuid

# Įsitikinkite, kad Django yra pakrautas (jei skriptas ne management komanda)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'skaps_project.settings')
django.setup()

from skaps.models import Period, CustomersGroup, CustomersGroupData, Customer, CustomerData, Prices, Orders, Payments, BankAccount

# --- Senojo SQLAlchemy modeliai (galima importuoti arba dubliuoti kaip anksčiau) ---
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, Integer, String, Float, ForeignKey, Table, Date, create_engine, text, MetaData, select
from sqlalchemy.orm import relationship, sessionmaker

Base = declarative_base()

group_account_association = Table('group_account', Base.metadata,
                                  Column('customers_group_id', Integer, ForeignKey('customers_group.id')),
                                  Column('account_number_id', Integer, ForeignKey('bank_account.id'))
                                  )

class OldPeriod(Base):
    __tablename__ = 'period'
    id = Column(Integer, primary_key=True)
    year = Column(String, nullable=False)
    month = Column(String, nullable=False)

class OldBankAccount(Base):
    __tablename__ = 'bank_account'
    id = Column(Integer, primary_key=True)
    account_number = Column(String, nullable=False, unique=True)

class OldCustomersGroup(Base):
    __tablename__ = 'customers_group'
    id = Column(Integer, primary_key=True)
    customers_group_name = Column(String, nullable=False)
    customers_group_kwh_meter_id = Column(String, nullable=False)
    customers_group_meter_type = Column(String, nullable=False)
    customers_group_balance = Column(Float, default=0)

class OldCustomersGroupData(Base):
    __tablename__ = 'customers_group_data'
    id = Column(Integer, primary_key=True)
    customers_group_id = Column(Integer, ForeignKey('customers_group.id'), nullable=False)
    customers_group_previos_kwh_data = Column(Integer, nullable=True)
    customers_group_new_kwh_data = Column(Integer, nullable=True)
    period_id = Column(Integer, ForeignKey('period.id'), nullable=False)

class OldCustomer(Base):
    __tablename__ = 'customer'
    id = Column(Integer, primary_key=True)
    customer_name = Column(String, nullable=False)
    customer_kwh_meter_id = Column(String, nullable=False)
    customer_meter_type = Column(String, nullable=False)
    customer_balance = Column(Float, default=0)
    customers_group_id = Column(Integer, ForeignKey('customers_group.id'), nullable=False)
    customer_email = Column(String, nullable=True)

class OldCustomerData(Base):
    __tablename__ = 'customer_data'
    id = Column(Integer, primary_key=True)
    period_id = Column(Integer, ForeignKey('period.id'), nullable=False)
    customer_id = Column(Integer, ForeignKey('customer.id'), nullable=False)
    customer_previos_kwh_data = Column(Integer, nullable=False)
    customer_new_kwh_data = Column(Integer, nullable=False)

class OldPrices(Base):
    __tablename__ = 'prices'
    id = Column(Integer, primary_key=True)
    kwh_price = Column(Float, nullable=False)
    price_service = Column(Float, nullable=False)
    price_additional = Column(Float, nullable=False)
    customers_group_id = Column(Integer, ForeignKey('customers_group.id'), nullable=False)
    period_id = Column(Integer, ForeignKey('period.id'), nullable=False)

class OldOrders(Base):
    __tablename__ = 'orders'
    id = Column(Integer, primary_key=True)
    customers_group_id = Column(Integer, ForeignKey('customers_group.id'), nullable=False)
    customers_group_size = Column(Integer, nullable=False)
    customer_id = Column(Integer, ForeignKey('customer.id'), nullable=True)
    period_id = Column(Integer, ForeignKey('period.id'), nullable=False)
    previos_kwh_data = Column(Integer, nullable=False)
    new_kwh_data = Column(Integer, nullable=False)
    kwh_difference = Column(Integer, nullable=False)
    kwh_price = Column(Float, nullable=False)
    total_kwh_price = Column(Float, nullable=False)
    price_service = Column(Float, nullable=False)
    price_additional = Column(Float, nullable=False)
    total_price = Column(Float, nullable=False)
    balance = Column(Float, nullable=True)
    pay = Column(Float, nullable=False)
    creation_date = Column(Date, nullable=False)

class OldPayments(Base):
    __tablename__ = 'payments'
    id = Column(Integer, primary_key=True)
    paid = Column(Float, nullable=False)
    paid_date = Column(Date, nullable=False)
    customers_group_id = Column(Integer, ForeignKey('customers_group.id'), nullable=True)
    customer_id = Column(Integer, ForeignKey('customer.id'), nullable=True)

# --- Pagrindinis kodas ---

def migrate_data():
    # 1. Prijungiame prie senojo DB
    DB_PATH = r"E:\Duomenai\Kestys\Desktop\CodeAcademy\PythonProject\SkApsUI\lib\dbase.db"
    engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)
    Session = sessionmaker(bind=engine)
    old_session = Session()

    # Sukursime map'us senų id į naujus UUID
    period_map = {}
    bank_account_map = {}
    customers_group_map = {}
    customer_map = {}

    print("Migracija pradedama...")

    # 2. Perkeliam Period
    for old_period in old_session.query(OldPeriod).all():
        new_period = Period.objects.create(
            id=uuid.uuid4(),
            year=old_period.year,
            month=old_period.month,
        )
        period_map[old_period.id] = new_period.id

    print(f"Perkelta Period: {len(period_map)}")

    # 3. Perkeliam BankAccount
    for old_acc in old_session.query(OldBankAccount).all():
        new_acc = BankAccount.objects.create(
            id=uuid.uuid4(),
            account_number=old_acc.account_number,
            bank_name="Nežinomas"  # jei senoje nėra bank_name, galima nurodyti default reikšmę
        )
        bank_account_map[old_acc.id] = new_acc.id

    print(f"Perkelta BankAccount: {len(bank_account_map)}")

    # 4. Perkeliam CustomersGroup
    for old_group in old_session.query(OldCustomersGroup).all():
        new_group = CustomersGroup.objects.create(
            id=uuid.uuid4(),
            customers_group_name=old_group.customers_group_name,
            customers_group_kwh_meter_id=old_group.customers_group_kwh_meter_id,
            customers_group_meter_type=old_group.customers_group_meter_type.lower(),  # patikrink, kad būtų sutampa su choices
            customers_group_balance=old_group.customers_group_balance,
        )
        customers_group_map[old_group.id] = new_group.id

    print(f"Perkelta CustomersGroup: {len(customers_group_map)}")

    # 4.1 Susiejam ManyToMany CustomersGroup - BankAccount
    for old_group in old_session.query(OldCustomersGroup).all():
        new_group = CustomersGroup.objects.get(id=customers_group_map[old_group.id])
        # surandam bank_account asociacijas per seną many-to-many lentelę
        # SQLAlchemy 'group_account' lentelė, kuri nėra modelyje, reikia ją nuskaityti tiesiogiai
        connection = engine.connect()
        metadata = MetaData()
        group_account = Table('group_account', metadata,
                              Column('account_number_id', Integer),
                              Column('customers_group_id', Integer))

        stmt = select(group_account.c.account_number_id).where(group_account.c.customers_group_id == old_group.id)
        result = connection.execute(stmt)
        for row in result:
            bank_acc_id = row[0]
            if bank_acc_id in bank_account_map:
                bank_acc = BankAccount.objects.get(id=bank_account_map[bank_acc_id])
                new_group.accounts.add(bank_acc)
        connection.close()

    print("Susieti CustomersGroup su BankAccount.")

    # 5. Perkeliam CustomersGroupData
    for old_cgd in old_session.query(OldCustomersGroupData).all():
        new_cgd = CustomersGroupData.objects.create(
            id=uuid.uuid4(),
            customers_group=CustomersGroup.objects.get(id=customers_group_map[old_cgd.customers_group_id]),
            customers_group_previos_kwh_data=old_cgd.customers_group_previos_kwh_data,
            customers_group_new_kwh_data=old_cgd.customers_group_new_kwh_data,
            period=Period.objects.get(id=period_map[old_cgd.period_id])
        )

    print("Perkelta CustomersGroupData.")

    # 6. Perkeliam Customer
    for old_customer in old_session.query(OldCustomer).all():
        new_customer = Customer.objects.create(
            id=uuid.uuid4(),
            customer_name=old_customer.customer_name,
            customer_kwh_meter_id=old_customer.customer_kwh_meter_id,
            customer_meter_type=old_customer.customer_meter_type.lower(),
            customer_balance=old_customer.customer_balance,
            customer_email=old_customer.customer_email,
            customers_group=CustomersGroup.objects.get(id=customers_group_map[old_customer.customers_group_id]),
        )
        customer_map[old_customer.id] = new_customer.id

    print(f"Perkelta Customer: {len(customer_map)}")

    # 7. Perkeliam CustomerData
    for old_cd in old_session.query(OldCustomerData).all():
        CustomerData.objects.create(
            id=uuid.uuid4(),
            period=Period.objects.get(id=period_map[old_cd.period_id]),
            customer=Customer.objects.get(id=customer_map[old_cd.customer_id]),
            customer_previos_kwh_data=old_cd.customer_previos_kwh_data,
            customer_new_kwh_data=old_cd.customer_new_kwh_data,
        )

    print("Perkelta CustomerData.")

    # 8. Perkeliam Prices
    for old_price in old_session.query(OldPrices).all():
        Prices.objects.create(
            id=uuid.uuid4(),
            kwh_price=old_price.kwh_price,
            price_service=old_price.price_service,
            price_additional=old_price.price_additional,
            customers_group=CustomersGroup.objects.get(id=customers_group_map[old_price.customers_group_id]),
            period=Period.objects.get(id=period_map[old_price.period_id]),
        )

    print("Perkelta Prices.")

    # 9. Perkeliam Orders
    for old_order in old_session.query(OldOrders).all():
        Orders.objects.create(
            id=uuid.uuid4(),
            customers_group=CustomersGroup.objects.get(id=customers_group_map[old_order.customers_group_id]),
            customers_group_size=old_order.customers_group_size,
            customer=Customer.objects.get(id=customer_map[old_order.customer_id]) if old_order.customer_id else None,
            period=Period.objects.get(id=period_map[old_order.period_id]),
            previos_kwh_data=old_order.previos_kwh_data,
            new_kwh_data=old_order.new_kwh_data,
            kwh_difference=old_order.kwh_difference,
            kwh_price=old_order.kwh_price,
            total_kwh_price=old_order.total_kwh_price,
            price_service=old_order.price_service,
            price_additional=old_order.price_additional,
            total_price=old_order.total_price,
            balance=old_order.balance,
            pay=old_order.pay,
            created_at=old_order.creation_date,
        )

    print("Perkelta Orders.")

    # 10. Perkeliam Payments
    for old_pay in old_session.query(OldPayments).all():
        Payments.objects.create(
            id=uuid.uuid4(),
            paid=old_pay.paid,
            created_at=old_pay.paid_date,
            customers_group=CustomersGroup.objects.get(id=customers_group_map[old_pay.customers_group_id]) if old_pay.customers_group_id else None,
            customer=Customer.objects.get(id=customer_map[old_pay.customer_id]) if old_pay.customer_id else None,
        )

    print("Perkelta Payments.")

    print("Migracija baigta sėkmingai!")

if __name__ == "__main__":
    migrate_data()
