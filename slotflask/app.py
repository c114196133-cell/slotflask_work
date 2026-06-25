from flask import Flask, jsonify, send_from_directory
from config import Config
from db import init_db
from auth_routes import auth_bp
from game_routes import game_bp
from topup_routes import topup_bp
from age_verify.routes import age_bp
from jackpot_model import get_jackpot_amount


def create_app():
    app = Flask(__name__)
    app.secret_key = Config.SECRET_KEY

    app.register_blueprint(age_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(game_bp)
    app.register_blueprint(topup_bp)

    @app.route("/api/jackpot")
    def api_jackpot():
        amount = get_jackpot_amount()
        return jsonify({"ok": True, "amount": amount})

    @app.route("/music/<path:filename>")
    def serve_music(filename):
        return send_from_directory("music", filename)

    print("正在初始化資料庫...")
    init_db()
    print("資料庫初始化完成")

    return app


app = create_app()


if __name__ == "__main__":
    print("正在啟動 Flask...")
    app.run(host="0.0.0.0", port=5000, debug=True)