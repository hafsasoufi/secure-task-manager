import os
from datetime import timedelta
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.middleware.proxy_fix import ProxyFix

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)  # derrière Nginx
app.config.update(
    SECRET_KEY=os.environ["SECRET_KEY"],
    SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL", "sqlite:///taches.db"),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE") == "1",
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
)
db = SQLAlchemy(app)
CSRFProtect(app)
limiter = Limiter(get_remote_address, app=app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)


class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)


with app.app_context():
    db.create_all()


@app.after_request
def security_headers(response):
    response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    return response


@app.route("/register", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def register():
    if request.method == "POST":
        name = request.form.get("username", "").strip()
        pwd = request.form.get("password", "")
        if not 3 <= len(name) <= 50 or len(pwd) < 10:
            flash("Nom : 3 à 50 caractères. Mot de passe : 10 caractères minimum.")
        elif User.query.filter_by(username=name).first():
            flash("Ce nom est déjà utilisé.")
        else:
            db.session.add(User(username=name, password=generate_password_hash(pwd)))
            db.session.commit()
            flash("Compte créé. Connectez-vous.")
            return redirect(url_for("login"))
    return render_template("auth.html", title="Inscription")


@app.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(username=request.form.get("username", "").strip()).first()
        if user and check_password_hash(user.password, request.form.get("password", "")):
            session.clear()
            session["user_id"] = user.id
            session.permanent = True
            return redirect(url_for("index"))
        flash("Identifiants incorrects.")
    return render_template("auth.html", title="Connexion")


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/", methods=["GET", "POST"])
def index():
    uid = session.get("user_id")
    if not uid:
        return redirect(url_for("login"))
    if request.method == "POST":
        title = request.form.get("title", "").strip()[:200]
        if title:
            db.session.add(Task(title=title, user_id=uid))
            db.session.commit()
        return redirect(url_for("index"))
    return render_template("index.html", tasks=Task.query.filter_by(user_id=uid).all())


@app.post("/delete/<int:task_id>")
def delete(task_id):
    # Un utilisateur ne peut supprimer que ses propres tâches
    task = Task.query.filter_by(id=task_id, user_id=session.get("user_id")).first() or abort(404)
    db.session.delete(task)
    db.session.commit()
    return redirect(url_for("index"))
