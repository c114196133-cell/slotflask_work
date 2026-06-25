from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify

from user_model import get_user_by_id
from topup_model import create_topup, get_user_topups, get_all_topups


topup_bp = Blueprint("topup", __name__)


def login_required():
    return "user_id" in session


def current_user_or_none():
    if not login_required():
        return None

    return get_user_by_id(session["user_id"])


@topup_bp.route("/topup", methods=["GET", "POST"])
def topup_page():
    user = current_user_or_none()

    if user is None:
        session.clear()
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        amount_text = request.form.get("amount", "0")

        try:
            amount = Decimal(str(amount_text))
        except InvalidOperation:
            flash("加值金額格式錯誤")
            return redirect(url_for("topup.topup_page"))

        if amount <= 0:
            flash("加值金額必須大於 0")
            return redirect(url_for("topup.topup_page"))

        if amount > Decimal("100000"):
            flash("單次加值金額不可超過 100000")
            return redirect(url_for("topup.topup_page"))

        try:
            result = create_topup(user["id"], amount)
            flash(f"加值成功，獲得 {result['coins_added']} 點")
            return redirect(url_for("topup.topup_page"))

        except Exception as e:
            print("Topup error:", e)
            flash("加值失敗，請稍後再試")
            return redirect(url_for("topup.topup_page"))

    fresh_user = get_user_by_id(user["id"])
    records = get_user_topups(user["id"])

    return render_template(
        "topup.html",
        user=fresh_user,
        records=records
    )


@topup_bp.route("/api/topup", methods=["POST"])
def topup_api():
    user = current_user_or_none()

    if user is None:
        return jsonify({
            "ok": False,
            "message": "尚未登入"
        }), 401

    data = request.get_json(silent=True) or {}

    try:
        amount = Decimal(str(data.get("amount", 0)))
    except InvalidOperation:
        return jsonify({
            "ok": False,
            "message": "加值金額格式錯誤"
        }), 400

    if amount <= 0:
        return jsonify({
            "ok": False,
            "message": "加值金額必須大於 0"
        }), 400

    if amount > Decimal("100000"):
        return jsonify({
            "ok": False,
            "message": "單次加值金額不可超過 100000"
        }), 400

    try:
        result = create_topup(user["id"], amount)

        return jsonify({
            "ok": True,
            "message": "加值成功",
            "amount": result["amount"],
            "coins_added": result["coins_added"],
            "current_balance": result["current_balance"]
        })

    except Exception as e:
        print("Topup API error:", e)

        return jsonify({
            "ok": False,
            "message": "加值失敗，請稍後再試"
        }), 500


@topup_bp.route("/admin/topups")
def admin_topups():
    user = current_user_or_none()

    if user is None:
        session.clear()
        return redirect(url_for("auth.login"))

    records = get_all_topups()

    return render_template(
        "admin_topups.html",
        user=user,
        records=records
    )


@topup_bp.route("/api/admin/topups")
def admin_topups_api():
    user = current_user_or_none()

    if user is None:
        return jsonify({
            "ok": False,
            "message": "尚未登入"
        }), 401

    records = get_all_topups()

    return jsonify({
        "ok": True,
        "topups": [
            {
                "id": r["id"],
                "user_id": r["user_id"],
                "username": r["username"],
                "amount": float(r["amount"]),
                "coins_added": r["coins_added"],
                "status": r["status"],
                "created_at": str(r["created_at"])
            }
            for r in records
        ]
    })