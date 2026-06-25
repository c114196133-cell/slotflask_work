from flask import Blueprint, render_template, request, redirect, session, url_for

age_bp = Blueprint("age", __name__, template_folder="templates")

REDIRECT_URL = "https://www.youtube.com/watch?v=XqZsoesa55w&list=RDXqZsoesa55w&start_radio=1"


@age_bp.route("/age-verify", methods=["GET", "POST"])
def verify():
    if request.method == "POST":
        answer = request.form.get("answer")

        if answer == "yes":
            session["age_verified"] = True
            return redirect(url_for("game.home"))
        else:
            return redirect(REDIRECT_URL)

    return render_template("age_verify.html", redirect_url=REDIRECT_URL)


@age_bp.before_app_request
def check_age_verification():
    """
    在每個請求前檢查是否已完成年齡驗證。
    排除靜態檔案和年齡驗證頁面本身。
    """
    # 不攔截靜態檔案
    if request.endpoint and request.endpoint == "static":
        return None

    # 不攔截年齡驗證頁面本身
    if request.endpoint and request.endpoint == "age.verify":
        return None

    # 不攔截 API 路由（jackpot polling 等）
    if request.path.startswith("/api/"):
        return None

    # 如果尚未驗證年齡，重導到年齡驗證頁面
    if not session.get("age_verified"):
        return redirect(url_for("age.verify"))

    return None
