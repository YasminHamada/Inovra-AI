import streamlit as st
from datetime import date
from sqlalchemy.engine import URL
from utils.normalization import normalize_drug_name
from sqlalchemy import (
    func,
    text,
    Text,
    Date,
    String,
    Column,
    inspect,
    Integer,
    Numeric,
    DateTime,
    ForeignKey,
    create_engine,
    UniqueConstraint
)

from sqlalchemy.orm import (
    declarative_base,
    sessionmaker,
    relationship
)


# Retrieve database connection URL
DATABASE_URL = st.secrets["SUPABASE_DB_URL"]
PASSWORD = st.secrets["PASWORD_DB"]  # Retrieve password from Streamlit secrets

DATABASE_URL = URL.create(
    drivername="postgresql+psycopg2",
    username="postgres.jjszlqctxuyvogrdksmi",
    password= PASSWORD,
    host="aws-0-eu-west-1.pooler.supabase.com",
    port=5432,
    database="postgres",
    query={"sslmode": "require"}
)
# Create database engine
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_size=3,
    max_overflow=2,
    pool_timeout=30,
)

# Create a session factory connected to the database engine
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)

Base = declarative_base() # Create the base class for all SQLAlchemy database models.

# Suppliers Table
class Supplier_DB(Base):
    __tablename__ = "suppliers"

    supplier_id = Column(Integer, primary_key=True, autoincrement=True)
    supplier_name = Column(String(255), nullable=False, unique=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    invoices = relationship("Invoice_DB", back_populates="supplier")

# Invoices Table
class Invoice_DB(Base):
    __tablename__ = "invoices"

    invoice_id = Column(Integer, primary_key=True, autoincrement=True)
    supplier_id = Column(
        Integer,
        ForeignKey("suppliers.supplier_id"),
        nullable=False
    )
    invoice_number = Column(String(100), nullable=False)
    invoice_date = Column(Date, nullable=True)
    subtotal = Column(Numeric(12, 2), nullable=True)
    tax = Column(Numeric(12, 2), nullable=True)
    total = Column(Numeric(12, 2), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    supplier = relationship("Supplier_DB", back_populates="invoices")

    items = relationship(
        "InvoiceItem_DB",
        back_populates="invoice",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint(
            "supplier_id",
            "invoice_number",
            name="uq_supplier_invoice"
        ),
    )

# Invoice Items Table
class InvoiceItem_DB(Base):
    __tablename__ = "invoice_items"

    item_id = Column(Integer, primary_key=True, autoincrement=True)
    invoice_id = Column(
        Integer,
        ForeignKey("invoices.invoice_id"),
        nullable=False
    )
    raw_line_text = Column(Text, nullable=True)
    name_raw = Column(String(500), nullable=False)
    normalized_name = Column(String(500), nullable=True)
    quantity = Column(Numeric(12, 3), nullable=True)
    unit_price = Column(Numeric(12, 2), nullable=True)
    discount_pct = Column(Numeric(5, 2), nullable=True)
    line_total = Column(Numeric(12, 2), nullable=True)
    invoice = relationship("Invoice_DB", back_populates="items")

# Create all tables in Supabase PostgreSQL
def create_tables():
    Base.metadata.create_all(bind=engine) 

# Save Invoice In Databaset

def save_invoice(invoice_data: dict):

    items_data = invoice_data["items"]

    # Normalize item names before saving
    for item in items_data:
        item["normalized_name"] = normalize_drug_name(
            item["name_raw"]
        )

    with SessionLocal.begin() as session:

        # Find existing supplier
        supplier = session.query(Supplier_DB).filter_by(
            supplier_name=invoice_data["supplier_name"]
        ).first()

        if supplier is None:
            supplier = Supplier_DB(
                supplier_name=invoice_data["supplier_name"]
            )

            session.add(supplier)
            session.flush()

        # Check for duplicate invoice
        existing_invoice = session.query(Invoice_DB).filter_by(
            supplier_id=supplier.supplier_id,
            invoice_number=invoice_data["invoice_number"]
        ).first()

        # If invoice already exists, return its information
        if existing_invoice:

            result = {
                "status": "already_exists",
                "invoice_id": existing_invoice.invoice_id,
                "invoice_number": existing_invoice.invoice_number,
                "supplier_id": supplier.supplier_id,
                "items_inserted": 0
            }

        else:

            # Create new invoice record
            invoice = Invoice_DB(
                supplier_id=supplier.supplier_id,
                invoice_number=invoice_data["invoice_number"],
                invoice_date=date.fromisoformat(
                    invoice_data["invoice_date"]
                ),
                subtotal=invoice_data["subtotal"],
                tax=invoice_data.get("tax"),
                total=invoice_data["total"]
            )

            session.add(invoice)
            session.flush()

            # Insert invoice items
            for item_data in items_data:

                item = InvoiceItem_DB(
                    invoice_id=invoice.invoice_id,
                    raw_line_text=item_data.get("raw_line_text"),
                    name_raw=item_data["name_raw"],
                    normalized_name=item_data["normalized_name"],
                    quantity=item_data["quantity"],
                    unit_price=item_data["unit_price"],
                    discount_pct=item_data.get("discount_pct"),
                    line_total=item_data["line_total"]
                )

                session.add(item)

            result = {
                "status": "saved",
                "invoice_id": invoice.invoice_id,
                "invoice_number": invoice.invoice_number,
                "supplier_id": supplier.supplier_id,
                "items_inserted": len(items_data)
            }

    return result


# Retrieve Historical Data
def get_supplier_history(supplier_id):

    with SessionLocal() as session:

        history = (
            session.query(
                Invoice_DB.invoice_number,
                Invoice_DB.invoice_date,
                InvoiceItem_DB.name_raw,
                InvoiceItem_DB.normalized_name,
                InvoiceItem_DB.quantity,
                InvoiceItem_DB.unit_price,
                InvoiceItem_DB.discount_pct,
                InvoiceItem_DB.line_total
            )
            .join(InvoiceItem_DB)
            .filter(Invoice_DB.supplier_id == supplier_id)
            .order_by(
                Invoice_DB.invoice_date.asc(),
                Invoice_DB.invoice_id.asc()
            )
            .all()
        )

        return history

# Retrieve Latest Invoice Data
def get_invoice_data(invoice_id):

    with SessionLocal() as session:

        invoice = session.query(Invoice_DB).filter_by(
            invoice_id=invoice_id
        ).first()

        if invoice is None:
            return None

        invoice_data = {
            "invoice_id": invoice.invoice_id,
            "invoice_number": invoice.invoice_number,
            "invoice_date": invoice.invoice_date,
            "supplier_id": invoice.supplier_id,

            "items": [
                {
                    "name_raw": item.name_raw,
                    "normalized_name": item.normalized_name,
                    "quantity": float(item.quantity) if item.quantity is not None else None,
                    "unit_price": float(item.unit_price) if item.unit_price is not None else None
                }
                for item in invoice.items
            ]
        }

        return invoice_data


# Retrieve Previous Supplier Prices
def get_previous_prices(current_invoice):

    with SessionLocal() as session:

        previous_prices = (
            session.query(
                InvoiceItem_DB.name_raw,
                InvoiceItem_DB.normalized_name,
                InvoiceItem_DB.unit_price,
                Invoice_DB.invoice_number,
                Invoice_DB.invoice_date,
                Invoice_DB.invoice_id
            )
            .join(Invoice_DB)
            .filter(
                Invoice_DB.supplier_id == current_invoice["supplier_id"],
                Invoice_DB.invoice_date < current_invoice["invoice_date"]
            )
            .order_by(
                Invoice_DB.invoice_date.desc(),
                Invoice_DB.invoice_id.desc()
            )
            .all()
        )

        return previous_prices
    
