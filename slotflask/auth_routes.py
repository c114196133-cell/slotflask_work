import re
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from mysql.connector.errors import IntegrityError
from user_model import create_user, get_user_by_username, update_user_password

auth_bp = Blueprint("auth", __name__)


def valid_username(username):
    return re.fullmatch(r"[A-Za-z0-9_]{3,20}", username) is not None


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not valid_username(username):
            flash("帳號只能使用英文、數字、底線，長度 3 到 20")
            return redirect(url_for("auth.register"))

        if len(password) < 8:
            flash("密碼至少需要 8 個字")
            return redirect(url_for("auth.register"))

        password_hash = generate_password_hash(password)

        try:
            create_user(username, password_hash)
            flash("註冊成功，請登入")
            return redirect(url_for("auth.login"))

        except IntegrityError:
            flash("這個帳號已經被使用")
            return redirect(url_for("auth.register"))

        except Exception:
            flash("註冊失敗，請稍後再試")
            return redirect(url_for("auth.register"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = get_user_by_username(username)

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session.pop("mode", None)
            return redirect(url_for("game.index"))

        flash("帳號或密碼錯誤")
        return redirect(url_for("auth.login"))

    return render_template("login.html")


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not username:
            flash("請輸入帳號")
            return redirect(url_for("auth.forgot_password"))

        user = get_user_by_username(username)
        if not user:
            flash("找不到該帳號")
            return redirect(url_for("auth.forgot_password"))

        if len(new_password) < 8:
            flash("密碼至少需要 8 個字")
            return redirect(url_for("auth.forgot_password"))

        if new_password != confirm_password:
            flash("兩次密碼輸入不一致")
            return redirect(url_for("auth.forgot_password"))

        password_hash = generate_password_hash(new_password)
        try:
            update_user_password(username, password_hash)
            flash("密碼重設成功，請使用新密碼登入")
            return redirect(url_for("auth.login"))
        except Exception:
            flash("重設密碼失敗，請稍後再試")
            return redirect(url_for("auth.forgot_password"))

    return render_template("forgot_password.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))