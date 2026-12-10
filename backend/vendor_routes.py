from datetime import date

from flask import Blueprint, jsonify

from helper import money, iso, current_store
from models import Vendor, AgreedCost, Promotion, VendorNotice

vendor_bp = Blueprint("vendors", __name__)


@vendor_bp.route("/api/vendors")
def list_vendors():
    store = current_store()
    vendors = Vendor.query.filter_by(user_id=store.id).order_by(Vendor.name).all()
    return jsonify([
        {"id": v.id, "name": v.name, "account_no": v.account_no, "terms": v.terms}
        for v in vendors
    ])


@vendor_bp.route("/api/vendors/<int:vendor_id>")
def vendor_detail(vendor_id):
    store = current_store()
    vendor = Vendor.query.filter_by(id=vendor_id, user_id=store.id).first_or_404()
    today = date.today()

    agreed_costs = AgreedCost.query.filter_by(vendor_id=vendor.id).order_by(AgreedCost.item_code).all()
    promotions = Promotion.query.filter_by(vendor_id=vendor.id).order_by(Promotion.start_date.desc()).all()
    notices = VendorNotice.query.filter_by(vendor_id=vendor.id).order_by(VendorNotice.notice_date.desc()).all()

    return jsonify({
        "id": vendor.id,
        "name": vendor.name,
        "account_no": vendor.account_no,
        "terms": vendor.terms,
        "agreed_costs": [{
            "id": c.id, "item_code": c.item_code, "description": c.description,
            "unit": c.unit, "pack_size": c.pack_size, "cost": money(c.cost),
            "updated_at": iso(c.updated_at),
        } for c in agreed_costs],
        "promotions": [{
            "id": p.id, "item_code": p.item_code, "description": p.description,
            "allowance_per_case": money(p.allowance_per_case),
            "start_date": iso(p.start_date), "end_date": iso(p.end_date),
            "is_active": p.start_date <= today <= p.end_date,
        } for p in promotions],
        "notices": [{
            "id": n.id, "notice_date": iso(n.notice_date),
            "subject": n.subject, "body": n.body,
        } for n in notices],
    })
