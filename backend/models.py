from datetime import datetime, timezone
from decimal import Decimal
from functools import cached_property

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()

TOL = Decimal("0.01")   # rounding tolerance for money comparisons
ZERO = Decimal("0")


def utcnow():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):  # UserMixin: is_authenticated, get_id(), etc. for Flask-Login
    """One store account. Logs in with username + password; every other table hangs off users.id."""
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.Text, unique=True, nullable=False)
    password_hash = db.Column(db.Text, nullable=False)  # salted hash, never the plain password
    store_name = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Vendor(db.Model):
    __tablename__ = "vendors"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    name = db.Column(db.Text, nullable=False)
    account_no = db.Column(db.Text)
    terms = db.Column(db.Text)
   


class AgreedCost(db.Model):
    """What the store agreed to pay per item. Deterministic check: price / pack size."""
    __tablename__ = "agreed_costs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    vendor_id = db.Column(db.Integer, db.ForeignKey("vendors.id"), nullable=False)
    item_code = db.Column(db.Text, nullable=False)
    description = db.Column(db.Text)
    unit = db.Column(db.Text)
    pack_size = db.Column(db.Integer)
    cost = db.Column(db.Numeric(10, 2), nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Promotion(db.Model):
    """Allowance owed per case in a date range. Deterministic check: missing allowance."""
    __tablename__ = "promotions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    vendor_id = db.Column(db.Integer, db.ForeignKey("vendors.id"), nullable=False)
    item_code = db.Column(db.Text, nullable=False)
    description = db.Column(db.Text)
    allowance_per_case = db.Column(db.Numeric(10, 2), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)


class VendorNotice(db.Model):
    """Agent evidence: price changes, policy notes, etc."""
    __tablename__ = "vendor_notices"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    vendor_id = db.Column(db.Integer, db.ForeignKey("vendors.id"), nullable=False)
    notice_date = db.Column(db.Date, nullable=False)
    subject = db.Column(db.Text)
    body = db.Column(db.Text)


class Invoice(db.Model):
    __tablename__ = "invoices"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    vendor_id = db.Column(db.Integer, db.ForeignKey("vendors.id"), nullable=False)
    invoice_number = db.Column(db.Text, nullable=False)
    invoice_date = db.Column(db.Date, nullable=False)
    total = db.Column(db.Numeric(10, 2))
    status = db.Column(db.Text, default="pending_review")
    image_path = db.Column(db.Text)
    uploaded_at = db.Column(db.DateTime(timezone=True), default=utcnow)
    vendor = db.relationship("Vendor")
    lines = db.relationship("InvoiceLine", backref="invoice", order_by="InvoiceLine.id")

    # ---- DB lookups (one query each per invoice, then cached on this object) ----
    @cached_property
    def agreed_costs(self):
        """{item_code: AgreedCost} for this store + vendor. Latest update wins."""
        rows = (AgreedCost.query
                .filter_by(user_id=self.user_id, vendor_id=self.vendor_id)
                .order_by(AgreedCost.updated_at)
                .all())
        return {r.item_code: r for r in rows}

    @cached_property
    def active_promotions(self):
        """{item_code: Promotion} running on this invoice's date."""
        rows = Promotion.query.filter(
            Promotion.user_id == self.user_id,
            Promotion.vendor_id == self.vendor_id,
            Promotion.start_date <= self.invoice_date,
            Promotion.end_date >= self.invoice_date,
        ).all()
        return {r.item_code: r for r in rows}

    # ---- totals ----
    @property
    def computed_total(self):
        """Sum of the printed line totals (credits/allowances are negative)."""
        return sum((line.line_total or ZERO for line in self.lines), ZERO)

    @property
    def total_variance(self):
        """Printed invoice total minus what the lines add up to. + = overbilled."""
        return None if self.total is None else self.total - self.computed_total

    # ---- checks ----
    @property
    def issues(self):
        found = [issue for line in self.lines for issue in line.issues]
        if self.total_variance is not None and abs(self.total_variance) > TOL:
            found.append({
                "type": "total_mismatch", "line_id": None, "item_code": None,
                "expected_value": self.computed_total, "actual_value": self.total,
                "amount": self.total_variance,
            })
        return found

    @property
    def amount_at_risk(self):
        return sum((i["amount"] for i in self.issues if i["amount"] > 0), ZERO)

    # ---- JSON for the endpoint ----
    @property
    def review(self):
        from helper import money, iso  # local import: helper imports models

        issues = self.issues
        return {
            "id": self.id,
            "invoice_number": self.invoice_number,
            "invoice_date": iso(self.invoice_date),
            "vendor": self.vendor.name,
            "status": self.status,
            "total": money(self.total),
            "computed_total": money(self.computed_total),
            "total_variance": money(self.total_variance),
            "amount_at_risk": money(sum((i["amount"] for i in issues if i["amount"] > 0), ZERO)),
            "lines": [line.review for line in self.lines],
            "issues": [{
                **i,
                "expected_value": money(i["expected_value"]),
                "actual_value": money(i["actual_value"]),
                "amount": money(i["amount"]),
            } for i in issues],
        }


class InvoiceLine(db.Model):
    """line_type: item | credit | allowance. handwritten_note is agent evidence.
    line_total is the amount as printed by the vendor; credit/allowance lines are negative."""
    __tablename__ = "invoice_lines"

    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey("invoices.id"), nullable=False)
    line_type = db.Column(db.Text, default="item")
    item_code = db.Column(db.Text)
    description = db.Column(db.Text)
    quantity = db.Column(db.Numeric)
    unit = db.Column(db.Text)
    unit_price = db.Column(db.Numeric(10, 2))
    line_total = db.Column(db.Numeric(10, 2))
    handwritten_note = db.Column(db.Text)

    # ---- line math ----
    @property
    def expected_total(self):
        """quantity x unit_price, rounded to cents."""
        if self.quantity is None or self.unit_price is None:
            return None
        total = (self.quantity * self.unit_price).quantize(TOL)
        # credits and allowances: positive quantity and price, negative line total
        return -total if self.line_type in ("credit", "allowance") else total

    @property
    def math_variance(self):
        """Printed line_total minus expected_total. + = overbilled."""
        if self.expected_total is None or self.line_total is None:
            return None
        return self.line_total - self.expected_total

    # ---- agreed cost ----
    @property
    def agreed_cost(self):
        if self.line_type != "item":
            return None
        return self.invoice.agreed_costs.get(self.item_code)

    @property
    def price_variance(self):
        """Billed unit_price minus agreed cost, per unit. + = overbilled."""
        if self.agreed_cost is None or self.unit_price is None:
            return None
        return self.unit_price - self.agreed_cost.cost

    @property
    def unit_mismatch(self):
        """Billed in a different unit than agreed (e.g. EA vs CS), so prices aren't comparable."""
        return self.agreed_cost is not None and self.unit != self.agreed_cost.unit

    # ---- promotion ----
    @property
    def promotion(self):
        if self.line_type != "item":
            return None
        return self.invoice.active_promotions.get(self.item_code)

    @property
    def allowance_owed(self):
        if self.promotion is None or self.quantity is None:
            return ZERO
        return (self.promotion.allowance_per_case * self.quantity).quantize(TOL)

    @property
    def allowance_given(self):
        """Allowance/credit lines on this invoice for the same item."""
        return sum((abs(line.line_total or ZERO) for line in self.invoice.lines
                    if line.line_type in ("allowance", "credit")
                    and line.item_code == self.item_code), ZERO)

    # ---- checks ----
    @property
    def issues(self):
        out = []

        def add(type_, expected, actual, amount):
            out.append({"type": type_, "line_id": self.id, "item_code": self.item_code,
                        "expected_value": expected, "actual_value": actual, "amount": amount})

        if self.math_variance is not None and abs(self.math_variance) > TOL:
            add("math_error", self.expected_total, self.line_total, self.math_variance)

        if self.unit_mismatch:
            add("pack_size_mismatch", None, None, ZERO)
        elif self.price_variance is not None and abs(self.price_variance) > TOL:
            add("price_mismatch", self.agreed_cost.cost, self.unit_price,
                (self.price_variance * self.quantity).quantize(TOL))

        missing = self.allowance_owed - self.allowance_given
        if missing > TOL:
            add("missing_allowance", self.allowance_owed, self.allowance_given, missing)

        return out

    # ---- JSON for the endpoint ----
    @property
    def review(self):
        from helper import money  # local import: helper imports models

        return {
            "id": self.id,
            "line_type": self.line_type,
            "item_code": self.item_code,
            "description": self.description,
            "quantity": None if self.quantity is None else f"{self.quantity.normalize():f}",
            "unit": self.unit,
            "unit_price": money(self.unit_price),
            "line_total": money(self.line_total),
            "expected_total": money(self.expected_total),
            "agreed_cost": money(self.agreed_cost.cost) if self.agreed_cost else None,
            "allowance_owed": money(self.allowance_owed),
            "handwritten_note": self.handwritten_note,
            "issue_types": [i["type"] for i in self.issues],
        }


class Upload(db.Model):
    """An uploaded invoice file, kept exactly as received. Nothing here is an invoice yet:
    /api/invoices/upload stores the file and returns a draft; /api/invoices/upload/save makes the invoice.
    status: parsed (read, never saved) | failed | saved
    """
    __tablename__ = "uploads"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    original_filename = db.Column(db.Text, nullable=False)
    size_bytes = db.Column(db.Integer, nullable=False)
    data = db.Column(db.LargeBinary, nullable=False)  # the raw file bytes
    uploaded_at = db.Column(db.DateTime(timezone=True), default=utcnow)
    status = db.Column(db.Text, nullable=False, default="parsed")
    error = db.Column(db.Text)  # why parsing failed (shown on the Uploads tab)
    invoice_id = db.Column(db.Integer, db.ForeignKey("invoices.id"))  # set by /upload/save
    parsed_draft = db.Column(db.JSON)  # what the parser produced, before any user edit
    file_map = db.Column(db.JSON)      # Gemini's map of the file, for debugging a bad read
    saved_draft = db.Column(db.JSON)   # the draft as saved, with the user's edits
    invoice = db.relationship("Invoice")


class Discrepancy(db.Model):
    """
    Written by deterministic checks (status='open'), then judged by the agent:
    status -> 'confirmed' (real issue) or 'explained' (false alarm), with explanation.
    type: price_mismatch | missing_allowance | pack_size_mismatch | math_error | total_mismatch
    """
    __tablename__ = "discrepancies"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    invoice_id = db.Column(db.Integer, db.ForeignKey("invoices.id"), nullable=False)
    invoice_line_id = db.Column(db.Integer, db.ForeignKey("invoice_lines.id"))
    type = db.Column(db.Text, nullable=False)
    item_code = db.Column(db.Text)
    expected_value = db.Column(db.Numeric(10, 2))
    actual_value = db.Column(db.Numeric(10, 2))
    amount = db.Column(db.Numeric(10, 2))
    status = db.Column(db.Text, default="open")
    explanation = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)
