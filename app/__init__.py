from pathlib import Path
from flask import Flask, render_template
from config import Config
from .extensions import db, login_manager, csrf

def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "info"

    from .models import User, Note, Tag
    from .auth import auth_bp
    from .notes import notes_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(notes_bp)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    def too_large(error):
        return "Upload too large. Maximum request size is 2 MB.", 413

    with app.app_context():
        db.create_all()

    return app
