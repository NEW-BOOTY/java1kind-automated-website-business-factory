# Copyright © Devin B. Royal. All Rights Reserved.
"""
JAVA1KIND™ Automated Website Business Factory
Product ID: J1K-WBF-005
Flask Web Application
"""

import io
import os
import secrets
import sys
import zipfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from flask import (Flask, Blueprint, render_template, request,
                   redirect, url_for, flash, jsonify, send_file, abort)
from flask_login import (LoginManager, UserMixin, login_required,
                         login_user, logout_user, current_user)
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash

from core.website_factory import WebsiteGenerator, BusinessInfo

# ─── App & extensions ─────────────────────────────────────────────────────────

DATA_DIR = os.environ.get("DATA_DIR", str(Path.home() / ".java1kind" / "wbf"))
Path(DATA_DIR).mkdir(parents=True, exist_ok=True)

app = Flask(__name__, template_folder="templates")
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", secrets.token_hex(32))
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", f"sqlite:///{DATA_DIR}/app.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["WTF_CSRF_TIME_LIMIT"] = None

db = SQLAlchemy(app)
csrf = CSRFProtect(app)
login_manager = LoginManager(app)
login_manager.login_view = "auth.login"

# ─── Models ───────────────────────────────────────────────────────────────────

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(200), unique=True, nullable=False)
    password_hash = db.Column(db.String(500), nullable=False)
    is_admin = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Website(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    industry = db.Column(db.String(100), default="")
    tagline = db.Column(db.String(300), default="")
    phone = db.Column(db.String(50), default="")
    email = db.Column(db.String(200), default="")
    address = db.Column(db.String(300), default="")
    city = db.Column(db.String(100), default="")
    state = db.Column(db.String(100), default="")
    description = db.Column(db.Text, default="")
    template_name = db.Column(db.String(100), default="")
    status = db.Column(db.String(50), default="draft")
    output_dir = db.Column(db.String(500), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class WebTemplate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    industry = db.Column(db.String(100), default="")
    description = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ─── Auth blueprint ────────────────────────────────────────────────────────────

auth = Blueprint("auth", __name__)


@auth.route("/setup", methods=["GET", "POST"])
def setup():
    if User.query.first():
        return redirect(url_for("auth.login"))
    if request.method == "POST":
        u = User(name=request.form["name"], email=request.form["email"])
        u.set_password(request.form["password"])
        db.session.add(u)
        db.session.commit()
        login_user(u)
        flash("Account created. Welcome!", "success")
        return redirect(url_for("main.dashboard"))
    return render_template("setup.html")


@auth.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    if not User.query.first():
        return redirect(url_for("auth.setup"))
    if request.method == "POST":
        u = User.query.filter_by(email=request.form["email"]).first()
        if u and u.check_password(request.form["password"]):
            login_user(u)
            return redirect(request.args.get("next") or url_for("main.dashboard"))
        flash("Invalid email or password.", "error")
    return render_template("login.html")


@auth.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))

# ─── Main blueprint ────────────────────────────────────────────────────────────

main = Blueprint("main", __name__)


@main.route("/")
@login_required
def dashboard():
    total = Website.query.count()
    generated = Website.query.filter_by(status="generated").count()
    in_progress = Website.query.filter_by(status="draft").count()
    recent = Website.query.order_by(Website.created_at.desc()).limit(5).all()
    stats = {
        "total": total,
        "generated": generated,
        "in_progress": in_progress,
    }
    return render_template("dashboard.html", stats=stats, recent=recent)


@main.route("/websites", methods=["GET", "POST"])
@login_required
def websites():
    if request.method == "POST":
        w = Website(
            name=request.form.get("name", "").strip(),
            industry=request.form.get("industry", "").strip(),
            tagline=request.form.get("tagline", "").strip(),
            phone=request.form.get("phone", "").strip(),
            email=request.form.get("email", "").strip(),
            address=request.form.get("address", "").strip(),
            city=request.form.get("city", "").strip(),
            state=request.form.get("state", "").strip(),
            description=request.form.get("description", "").strip(),
        )
        db.session.add(w)
        db.session.commit()
        flash(f"Website project '{w.name}' created.", "success")
        return redirect(url_for("main.websites"))
    items = Website.query.order_by(Website.created_at.desc()).all()
    gen = WebsiteGenerator()
    industries = gen.list_industries()
    return render_template("websites.html", items=items, industries=industries)


@main.route("/websites/<int:website_id>")
@login_required
def website_detail(website_id):
    w = Website.query.get_or_404(website_id)
    files = []
    if w.output_dir and Path(w.output_dir).exists():
        for f in sorted(Path(w.output_dir).iterdir()):
            if f.is_file():
                files.append({"name": f.name, "size": f.stat().st_size})
    gen = WebsiteGenerator()
    industries = gen.list_industries()
    industry_name = next(
        (i["name"] for i in industries if i["id"] == w.industry), w.industry
    )
    return render_template(
        "website_detail.html",
        w=w,
        files=files,
        industry_name=industry_name,
    )


@main.route("/websites/<int:website_id>/generate", methods=["POST"])
@login_required
def generate_website(website_id):
    w = Website.query.get_or_404(website_id)
    output_dir = str(Path(DATA_DIR) / str(w.id))
    try:
        info = BusinessInfo(
            business_name=w.name,
            industry_id=w.industry,
            tagline=w.tagline or "",
            phone=w.phone or "",
            email=w.email or "",
            address=w.address or "",
            city=w.city or "",
            state=w.state or "",
            description=w.description or "",
        )
        gen = WebsiteGenerator()
        website_obj = gen.generate(info)
        created_files = gen.export_to_directory(website_obj, output_dir, info)

        # Verify index.html actually exists on disk before claiming success
        index_path = Path(output_dir) / "index.html"
        if not index_path.exists():
            raise RuntimeError("index.html was not written to disk")

        w.status = "generated"
        w.output_dir = output_dir
        db.session.commit()

        file_list = []
        for f in sorted(Path(output_dir).iterdir()):
            if f.is_file():
                file_list.append({"name": f.name, "size": f.stat().st_size})

        seo_score = website_obj.seo_report.get("score", 0)
        return jsonify({
            "ok": True,
            "files": file_list,
            "seo_score": seo_score,
            "output_dir": output_dir,
        })

    except Exception as exc:
        w.status = "error"
        db.session.commit()
        return jsonify({"ok": False, "error": str(exc)}), 500


@main.route("/websites/<int:website_id>/preview")
@login_required
def preview_website(website_id):
    w = Website.query.get_or_404(website_id)
    if not w.output_dir or not (Path(w.output_dir) / "index.html").exists():
        abort(404)
    index_html = (Path(w.output_dir) / "index.html").read_text(encoding="utf-8")
    return render_template("website_detail.html",
                           w=w,
                           files=[],
                           industry_name=w.industry,
                           preview_html=index_html)


@main.route("/websites/<int:website_id>/download")
@login_required
def download_website(website_id):
    w = Website.query.get_or_404(website_id)
    if not w.output_dir or not Path(w.output_dir).exists():
        abort(404)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        base = Path(w.output_dir)
        for f in sorted(base.iterdir()):
            if f.is_file():
                zf.write(f, arcname=f.name)
    buf.seek(0)
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in w.name)
    return send_file(
        buf,
        as_attachment=True,
        download_name=f"{safe_name}-website.zip",
        mimetype="application/zip",
    )


@main.route("/websites/<int:website_id>/files")
@login_required
def website_files(website_id):
    w = Website.query.get_or_404(website_id)
    if not w.output_dir or not Path(w.output_dir).exists():
        return jsonify({"files": []})
    file_list = []
    for f in sorted(Path(w.output_dir).iterdir()):
        if f.is_file():
            file_list.append({"name": f.name, "size": f.stat().st_size})
    return jsonify({"files": file_list})


@main.route("/api/industries")
@login_required
def api_industries():
    gen = WebsiteGenerator()
    return jsonify(gen.list_industries())


@main.route("/api/stats")
@login_required
def api_stats():
    total = Website.query.count()
    generated = Website.query.filter_by(status="generated").count()
    draft = Website.query.filter_by(status="draft").count()
    templates = WebTemplate.query.count()
    return jsonify({
        "status": "ok",
        "stats": {
            "total": total,
            "generated": generated,
            "draft": draft,
            "templates": templates,
        },
    })

# ─── App init ─────────────────────────────────────────────────────────────────

app.register_blueprint(auth)
app.register_blueprint(main)


@app.before_request
def first_run_check():
    allowed = ["auth.setup", "auth.login", "static"]
    if request.endpoint and not any(request.endpoint.startswith(e) for e in allowed):
        if not User.query.first():
            return redirect(url_for("auth.setup"))


with app.app_context():
    db.create_all()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", os.environ.get("FLASK_PORT", 5005)))
    host = os.environ.get("HOST", "127.0.0.1")
    print("JAVA1KIND™ Automated Website Business Factory — J1K-WBF-005")
    print("Copyright © Devin B. Royal. All Rights Reserved.")
    print(f"Running at http://{host}:{port}")
    app.run(host=host, port=port, debug=os.environ.get("DEBUG", "").lower() == "true")

# Copyright © Devin B. Royal. All Rights Reserved.
