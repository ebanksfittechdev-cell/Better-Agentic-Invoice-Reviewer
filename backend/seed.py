"""
Reset the database and load demo data for the invoice reviewer.

Scenarios this data sets up:
  4471 Crushed Tomatoes  billed $24.50 vs agreed $22.00 -> code flags it;
                         agent finds the 10/20 price-increase notice -> EXPLAINED
  2210 Olive Oil         billed $52.00 vs agreed $48.00 -> code flags it;
                         no notice, note, or credit -> CONFIRMED overcharge
  3305 Flour             promo says $1.00/case allowance, none on the invoice -> code flags it;
                         handwritten note says it's billed back separately -> EXPLAINED
  5120 Sugar             matches the agreement -> no discrepancy
"""
from datetime import date
from decimal import Decimal

from app import app
from models import (
    db, User, Vendor, AgreedCost, Promotion, VendorNotice, Invoice, InvoiceLine,
    Discrepancy,
)


def seed():
    # WARNING: wipes every table so the demo starts clean each run
    db.drop_all()
    db.create_all()

    # --- Store (demo login: admin / password; all seed data below belongs to this store) ---
    store = User(store_name="Main Street Market", username="admin")
    store.set_password("password")
    db.session.add(store)
    db.session.flush()  # assigns store.id

    # --- Vendor ---
    vendor = Vendor(
        user_id=store.id,
        name="Sunrise Foods Distribution",
        account_no="SF-00417",
        terms="Net 30",
    )
    db.session.add(vendor)
    db.session.flush()

    ids = {"user_id": store.id, "vendor_id": vendor.id}

    # --- Agreed costs (the vendor agreement) ---
    db.session.add_all([
        AgreedCost(**ids, item_code="4471", description="Crushed Tomatoes #10",
                   unit="CS", pack_size=6, cost=Decimal("22.00")),
        AgreedCost(**ids, item_code="2210", description="Olive Oil 1 gal",
                   unit="CS", pack_size=4, cost=Decimal("48.00")),
        AgreedCost(**ids, item_code="3305", description="All-Purpose Flour 50 lb",
                   unit="BAG", pack_size=1, cost=Decimal("18.50")),
        AgreedCost(**ids, item_code="5120", description="Granulated Sugar 25 lb",
                   unit="BAG", pack_size=1, cost=Decimal("15.75")),
    ])

    # --- Promotion ---
    db.session.add(Promotion(
        **ids, item_code="3305", description="November flour allowance",
        allowance_per_case=Decimal("1.00"),
        start_date=date(2026, 11, 1), end_date=date(2026, 11, 30),
    ))

    # --- Vendor notice (agent evidence) ---
    db.session.add(VendorNotice(
        **ids, notice_date=date(2026, 10, 20),
        subject="Price adjustment effective November 1",
        body=("Due to increased canning costs, item 4471 Crushed Tomatoes #10 "
              "will increase from $22.00 to $24.50 per case effective 11/1/2026."),
    ))

    # --- Invoice with lines ---
    invoice = Invoice(
        **ids, invoice_number="INV-10293", invoice_date=date(2026, 11, 3),
        total=Decimal("1001.00"), status="pending_review",
    )
    db.session.add(invoice)
    db.session.flush()

    tomatoes = InvoiceLine(invoice_id=invoice.id, item_code="4471",
                           description="Crushed Tomatoes #10", quantity=Decimal("10"),
                           unit="CS", unit_price=Decimal("24.50"), line_total=Decimal("245.00"))
    olive_oil = InvoiceLine(invoice_id=invoice.id, item_code="2210",
                            description="Olive Oil 1 gal", quantity=Decimal("5"),
                            unit="CS", unit_price=Decimal("52.00"), line_total=Decimal("260.00"))
    flour = InvoiceLine(invoice_id=invoice.id, item_code="3305",
                        description="All-Purpose Flour 50 lb", quantity=Decimal("20"),
                        unit="BAG", unit_price=Decimal("18.50"), line_total=Decimal("370.00"),
                        handwritten_note="allowance billed back separately - JR")
    sugar = InvoiceLine(invoice_id=invoice.id, item_code="5120",
                        description="Granulated Sugar 25 lb", quantity=Decimal("8"),
                        unit="BAG", unit_price=Decimal("15.75"), line_total=Decimal("126.00"))
    db.session.add_all([tomatoes, olive_oil, flour, sugar])
    db.session.flush()  # assigns line ids

    # --- Stand-in discrepancies ---
    # What the deterministic checker + agent will produce. Remove once they exist.
    

    # --- Older, already-approved invoice (history) ---
    older = Invoice(
        **ids, invoice_number="INV-10177", invoice_date=date(2026, 10, 14),
        total=Decimal("239.00"), status="approved",
    )
    db.session.add(older)
    db.session.flush()

    db.session.add_all([
        InvoiceLine(invoice_id=older.id, item_code="4471",
                    description="Crushed Tomatoes #10", quantity=Decimal("8"),
                    unit="CS", unit_price=Decimal("22.00"), line_total=Decimal("176.00")),
        InvoiceLine(invoice_id=older.id, item_code="5120",
                    description="Granulated Sugar 25 lb", quantity=Decimal("4"),
                    unit="BAG", unit_price=Decimal("15.75"), line_total=Decimal("63.00")),
    ])

    db.session.commit()

    for model in (User, Vendor, AgreedCost, Promotion, VendorNotice, Invoice, InvoiceLine,
                  Discrepancy):
        print(f"{model.__tablename__:<16} {db.session.query(model).count()} rows")


if __name__ == "__main__":
    with app.app_context():
        seed()
