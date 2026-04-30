from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from datetime import datetime, date
from sqlalchemy import text
import json

from models import db, User, OneToOne

app = Flask(__name__)
app.config["SECRET_KEY"] = "change-this-secret"
# MySQL database configuration (password special chars must be URL-encoded)
app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://root:Welcome%40%4000@localhost/one2one"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# no special directories needed


def create_tables_and_seed():
    # initialize database tables
    db.create_all()

    # Add admin_rating column if missing (MySQL/SQLite safe fallback)
    try:
        engine = db.engine
        dialect = engine.dialect.name
        if dialect == "mysql":
            existing = db.session.execute(
                text("SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME='one_to_ones' AND COLUMN_NAME='admin_rating'")
            ).fetchone()
            if not existing:
                db.session.execute(text("ALTER TABLE one_to_ones ADD COLUMN admin_rating INT DEFAULT NULL"))
                db.session.commit()
            
            # Add point_completion column if missing
            existing = db.session.execute(
                text("SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME='one_to_ones' AND COLUMN_NAME='point_completion'")
            ).fetchone()
            if not existing:
                db.session.execute(text("ALTER TABLE one_to_ones ADD COLUMN point_completion LONGTEXT DEFAULT NULL"))
                db.session.commit()
        else:
            cols = [row[1] for row in db.session.execute(text("PRAGMA table_info(one_to_ones)")).fetchall()]
            if "admin_rating" not in cols:
                db.session.execute(text("ALTER TABLE one_to_ones ADD COLUMN admin_rating INTEGER"))
                db.session.commit()
            if "point_completion" not in cols:
                db.session.execute(text("ALTER TABLE one_to_ones ADD COLUMN point_completion TEXT"))
                db.session.commit()
    except Exception as exc:
        db.session.rollback()
        print("Database migration issue while adding columns:", exc)
        raise

    # Add team and created_by_admin_id columns if missing (MySQL/SQLite safe fallback)
    try:
        engine = db.engine
        dialect = engine.dialect.name
        if dialect == "mysql":
            existing = db.session.execute(
                text("SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME='users' AND COLUMN_NAME='team'")
            ).fetchone()
            if not existing:
                db.session.execute(text("ALTER TABLE users ADD COLUMN team VARCHAR(120) DEFAULT NULL"))
                db.session.commit()

            existing = db.session.execute(
                text("SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME='users' AND COLUMN_NAME='created_by_admin_id'")
            ).fetchone()
            if not existing:
                db.session.execute(text("ALTER TABLE users ADD COLUMN created_by_admin_id INT DEFAULT NULL"))
                db.session.commit()
        else:
            cols = [row[1] for row in db.session.execute(text("PRAGMA table_info(users)")).fetchall()]
            if "team" not in cols:
                db.session.execute(text("ALTER TABLE users ADD COLUMN team TEXT"))
                db.session.commit()
            if "created_by_admin_id" not in cols:
                db.session.execute(text("ALTER TABLE users ADD COLUMN created_by_admin_id INTEGER"))
                db.session.commit()
    except Exception as exc:
        db.session.rollback()
        print("Database migration issue while adding team/created_by_admin_id columns:", exc)
        raise

    # Create superadmin if not exists
    if not User.query.filter_by(email="deepak.ranjan.mishra@karix.com").first():
        superadmin_pw_hash = bcrypt.generate_password_hash("superadmin123").decode("utf-8")
        superadmin = User(
            name="Deepak Ranjan Mishra",
            email="deepak.ranjan.mishra@karix.com",
            password_hash=superadmin_pw_hash,
            role="superadmin",
            team="Corporate",
        )
        db.session.add(superadmin)
        db.session.commit()

    # Create team-specific admins if not exists
    teams = [
        ("Akash", "akash@karix.com", "INTL Support"),
        ("Vijay", "vijay@karix.com", "Domestic Support"),
    ]
    default_admin_password = "admin123"
    pw_hash = bcrypt.generate_password_hash(default_admin_password).decode("utf-8")
    
    for name, email, team in teams:
        if not User.query.filter_by(email=email).first():
            admin = User(
                name=name,
                email=email,
                password_hash=pw_hash,
                role="admin",
                team=team,
            )
            db.session.add(admin)
    
    # Create 50 test members if they don't exist, assigned to teams
    test_members = [
        ("Nikhil S", "nikhil.s@karix.com", "INTL Support"),
        ("Rakesh Hugar", "rakesh.hugar@karix.com", "INTL Support"),
        ("Varun Pattankar", "varun.pattankar@karix.com", "Domestic Support"),
        ("Yogeshwari Yadav", "yogeshwari.yadav@karix.com", "Domestic Support"),
    ]
    
    default_password = "password123"
    pw_hash = bcrypt.generate_password_hash(default_password).decode("utf-8")
    
    for name, email, team in test_members:
        if not User.query.filter_by(email=email).first():
            user = User(
                name=name,
                email=email,
                password_hash=pw_hash,
                role="user",
                team=team,
            )
            db.session.add(user)
    
    db.session.commit()


@app.route("/")
def index():
    if current_user.is_authenticated:
        if current_user.is_admin():
            return redirect(url_for("admin_dashboard"))
        return redirect(url_for("user_dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        user = User.query.filter_by(email=email).first()
        if user and bcrypt.check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for("index"))
        flash("Invalid credentials", "danger")
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


# ----------------- Admin views -----------------

@app.route("/admin/dashboard")
@login_required
def admin_dashboard():
    if not current_user.is_admin():
        return redirect(url_for("user_dashboard"))

    selected_admin_id = request.args.get("selected_admin_id")
    selected_admin = None

    view = request.args.get("view", "admins")

    if current_user.is_super_admin():
        admins = User.query.filter(User.role == "admin").all()
        if selected_admin_id:
            selected_admin = User.query.filter_by(id=int(selected_admin_id), role="admin").first()
            if selected_admin:
                users = User.query.filter(User.role == "user", User.created_by_admin_id == selected_admin.id).all()
            else:
                users = User.query.filter(User.role == "user").all()
        else:
            users = User.query.filter(User.role == "user").all()
        team_user_ids = [u.id for u in users]
    else:
        # Regular admin sees only their team
        admins = []
        users = User.query.filter(User.role == "user", User.team == current_user.team).all()
        team_user_ids = [u.id for u in users]

    month = request.args.get("month") or datetime.now().strftime("%Y-%m")
    show_all = request.args.get("all_months") == "1"

    if show_all:
        one2ones = OneToOne.query.filter(OneToOne.user_id.in_(team_user_ids)).order_by(OneToOne.due_date.asc()).all()
    else:
        one2ones = (
            OneToOne.query.filter(OneToOne.user_id.in_(team_user_ids), OneToOne.month == month)
            .order_by(OneToOne.due_date.asc())
            .all()
        )

    total = len(one2ones)
    completed = len([t for t in one2ones if t.status == "DONE"])
    pending = total - completed

    def task_score(task):
        user_score = (task.rating or 0) / 5 if task.rating else None
        admin_score = (task.admin_rating or 0) / 5 if task.admin_rating else None
        if user_score is not None and admin_score is not None:
            return (user_score + admin_score) / 2
        if user_score is not None:
            return user_score
        if admin_score is not None:
            return admin_score
        return 0

    performance_score = 0
    if total > 0:
        performance_score = round(sum(task_score(t) for t in one2ones) / total * 100, 2)

    avg_user_rating = None
    user_ratings = [t.rating for t in one2ones if t.rating]
    if user_ratings:
        avg_user_rating = round(sum(user_ratings) / len(user_ratings), 2)

    avg_admin_rating = None
    admin_ratings = [t.admin_rating for t in one2ones if t.admin_rating]
    if admin_ratings:
        avg_admin_rating = round(sum(admin_ratings) / len(admin_ratings), 2)

    # Calculate member performance
    user_stats = []
    admin_stats = []

    if current_user.is_super_admin():
        for admin in admins:
            admin_one2ones = OneToOne.query.filter_by(user_id=admin.id).order_by(OneToOne.due_date.asc()).all()
            total_assigned = len(admin_one2ones)
            completed_count = len([t for t in admin_one2ones if t.status == "DONE"])
            avg_rating = None
            if completed_count > 0:
                ratings = [t.rating for t in admin_one2ones if t.rating]
                if ratings:
                    avg_rating = round(sum(ratings) / len(ratings), 2)
            admin_stats.append({
                'user': admin,
                'total_assigned': total_assigned,
                'completed': completed_count,
                'pending': total_assigned - completed_count,
                'avg_rating': avg_rating
            })

    for person in users:
        person_one2ones = OneToOne.query.filter_by(user_id=person.id).order_by(OneToOne.due_date.asc()).all()
        total_assigned = len(person_one2ones)
        completed_count = len([t for t in person_one2ones if t.status == "DONE"])
        avg_rating = None
        if completed_count > 0:
            ratings = [t.rating for t in person_one2ones if t.rating]
            if ratings:
                avg_rating = round(sum(ratings) / len(ratings), 2)
        
        user_stats.append({
            'user': person,
            'total_assigned': total_assigned,
            'completed': completed_count,
            'pending': total_assigned - completed_count,
            'avg_rating': avg_rating
        })

    # Get 1:1 history - all completed 1:1s grouped by month
    history_one2ones = (
        OneToOne.query.filter(OneToOne.user_id.in_(team_user_ids), OneToOne.status == "DONE")
        .order_by(OneToOne.month.desc(), OneToOne.due_date.desc())
        .all()
    )
    
    # Group by month
    from collections import defaultdict
    history_by_month = defaultdict(list)
    for t in history_one2ones:
        history_by_month[t.month].append(t)

    return render_template(
        "admin_dashboard.html",
        users=users,
        month=month,
        total=total,
        completed=completed,
        pending=pending,
        one2ones=one2ones,
        performance_score=performance_score,
        avg_user_rating=avg_user_rating,
        avg_admin_rating=avg_admin_rating,
        show_all=show_all,
        view=view,
        admin_stats=admin_stats,
        user_stats=user_stats,
        selected_admin=selected_admin,
        history_by_month=history_by_month,
    )


@app.route("/admin/rate_one2one/<int:task_id>", methods=["POST"])
@login_required
def admin_rate_one2one(task_id):
    if not current_user.is_admin():
        return redirect(url_for("user_dashboard"))

    task = OneToOne.query.get_or_404(task_id)
    # Superadmin can rate any task, regular admin only their team
    if not current_user.is_super_admin() and task.user.team != current_user.team:
        flash("Access denied: Task not in your team.", "danger")
        return redirect(url_for("admin_dashboard"))
    
    rating_str = request.form.get("admin_rating", "").strip()
    try:
        rating = int(rating_str)
        if rating < 1 or rating > 10:
            raise ValueError
    except ValueError:
        flash("Admin rating must be an integer from 1 to 10.", "danger")
        return redirect(url_for("admin_member_detail", user_id=task.user_id))

    task.admin_rating = rating
    db.session.commit()
    flash("Admin feedback saved.", "success")
    return redirect(url_for("admin_member_detail", user_id=task.user_id))


@app.route("/admin/create_user", methods=["POST"])
@login_required
def admin_create_user():
    if not current_user.is_admin():
        return redirect(url_for("user_dashboard"))
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "").strip()
    
    # Validate name contains only letters and spaces
    if not name:
        flash("Name is required.", "danger")
        return redirect(url_for("admin_dashboard"))
    
    if not name.replace(" ", "").isalpha():
        flash("Name should only contain letters and spaces (no numbers or special characters).", "danger")
        return redirect(url_for("admin_dashboard"))
    
    # Validate email format
    if not email:
        flash("Email is required.", "danger")
        return redirect(url_for("admin_dashboard"))
    
    # Validate password is required
    if not password:
        flash("Password is required for new users.", "danger")
        return redirect(url_for("admin_dashboard"))
    
    if len(password) < 6:
        flash("Password must be at least 6 characters long.", "danger")
        return redirect(url_for("admin_dashboard"))
    
    # Check if user already exists
    if User.query.filter_by(email=email).first():
        flash("User with this email already exists.", "danger")
        return redirect(url_for("admin_dashboard"))
    
    pw_hash = bcrypt.generate_password_hash(password).decode("utf-8")
    user = User(
        name=name,
        email=email,
        password_hash=pw_hash,
        role="user",
        team=current_user.team,
        created_by_admin_id=current_user.id,
    )
    db.session.add(user)
    db.session.commit()
    flash("User created", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/create_admin", methods=["POST"])
@login_required
def admin_create_admin():
    if not current_user.is_super_admin():
        flash("Access denied: Only super admin can create admins.", "danger")
        return redirect(url_for("admin_dashboard"))
    
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "").strip()
    team = request.form.get("team", "").strip()
    
    # Validate name contains only letters and spaces
    if not name:
        flash("Name is required.", "danger")
        return redirect(url_for("admin_dashboard"))
    
    if not name.replace(" ", "").isalpha():
        flash("Name should only contain letters and spaces (no numbers or special characters).", "danger")
        return redirect(url_for("admin_dashboard"))
    
    # Validate email format
    if not email:
        flash("Email is required.", "danger")
        return redirect(url_for("admin_dashboard"))
    
    # Validate team
    if not team:
        flash("Team is required.", "danger")
        return redirect(url_for("admin_dashboard"))
    
    # Validate password is required
    if not password:
        flash("Password is required for new admins.", "danger")
        return redirect(url_for("admin_dashboard"))
    
    if len(password) < 6:
        flash("Password must be at least 6 characters long.", "danger")
        return redirect(url_for("admin_dashboard"))
    
    # Check if user already exists
    if User.query.filter_by(email=email).first():
        flash("User with this email already exists.", "danger")
        return redirect(url_for("admin_dashboard"))
    
    pw_hash = bcrypt.generate_password_hash(password).decode("utf-8")
    admin = User(
        name=name,
        email=email,
        password_hash=pw_hash,
        role="admin",
        team=team,
        created_by_admin_id=current_user.id,
    )
    db.session.add(admin)
    db.session.commit()
    flash(f"Admin {name} created for {team} team", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/assign_one2one", methods=["POST"])
@login_required
def admin_assign_one2one():
    if not current_user.is_admin():
        return redirect(url_for("user_dashboard"))

    user_id = int(request.form.get("user_id"))
    user = User.query.get_or_404(user_id)
    # Superadmin can assign to any user, regular admin only their team
    if not current_user.is_super_admin() and user.team != current_user.team:
        flash("Access denied: User not in your team.", "danger")
        return redirect(url_for("get_assign_form"))
    
    month = request.form.get("month")
    task_points_list = request.form.getlist("task_points")
    task_quantity_list = request.form.getlist("task_quantity")
    
    # Combine points with optional quantities. Preserve all entered points.
    combined_points = []
    for idx, point in enumerate(task_points_list):
        point = point.strip()
        qty = ""
        if idx < len(task_quantity_list):
            qty = task_quantity_list[idx].strip()
        if point:
            if qty and qty.isdigit():
                combined_points.append(f"{point}:{qty}")
            else:
                combined_points.append(point)
    
    task_points = ','.join(combined_points)
    
    # Validate at least one point is provided
    if not task_points or task_points.strip() == '':
        flash("Please provide at least one task/point to assign.", "danger")
        return redirect(url_for("get_assign_form"))

    # Since due_date isn't in the form anymore, derive a safe default from the month.
    try:
        year, mon = (int(x) for x in month.split('-'))
        due_date = date(year, mon, 1)
    except Exception:
        due_date = date.today()

    task = OneToOne(
        user_id=user_id,
        month=month,
        due_date=due_date,
        status="PENDING",
        task_points=task_points,
    )
    db.session.add(task)
    db.session.commit()
    flash("1:1 assigned successfully!", "success")
    return redirect(url_for("get_assign_form"))


@app.route("/admin/assign_form")
@login_required
def get_assign_form():
    if not current_user.is_admin():
        return redirect(url_for("user_dashboard"))
    
    # Get all available users for assignment
    if current_user.is_super_admin():
        users = User.query.filter_by(role="user").all()
    else:
        users = User.query.filter_by(role="user", team=current_user.team).all()
    
    month = request.args.get("month", datetime.now().strftime("%Y-%m"))
    
    return render_template("admin_assign_one2one.html", users=users, month=month)


# ----------------- User views -----------------

@app.route("/admin/member/<int:user_id>")
@login_required
def admin_member_detail(user_id):
    if not current_user.is_admin():
        return redirect(url_for("user_dashboard"))
    
    user = User.query.get_or_404(user_id)
    # Superadmin can access any user, regular admin only their team
    if not current_user.is_super_admin() and user.team != current_user.team:
        flash("Access denied: User not in your team.", "danger")
        return redirect(url_for("admin_dashboard"))
    
    all_one2ones = OneToOne.query.filter_by(user_id=user_id).order_by(OneToOne.due_date.asc()).all()

    def is_done(task):
        return str(task.status or "").upper() == "DONE"

    completed_tasks = [t for t in all_one2ones if is_done(t)]
    # Sort completed tasks by month descending (most recent first), then by due_date descending
    completed_tasks = sorted(completed_tasks, key=lambda t: (t.month, t.due_date), reverse=True)
    total_assigned = len(all_one2ones)
    completed_count = len(completed_tasks)
    pending_count = total_assigned - completed_count

    user_ratings = [t.rating for t in completed_tasks if t.rating is not None]
    avg_user_rating = round(sum(user_ratings) / len(user_ratings), 2) if user_ratings else None

    admin_ratings = [t.admin_rating for t in completed_tasks if t.admin_rating is not None]
    avg_admin_rating = round(sum(admin_ratings) / len(admin_ratings), 2) if admin_ratings else None

    point_completion_map = {}
    for task in all_one2ones:
        if task.point_completion:
            try:
                point_completion_map[task.id] = json.loads(task.point_completion)
            except Exception:
                point_completion_map[task.id] = {}
        else:
            point_completion_map[task.id] = {}

    def task_score(task):
        user_score = (task.rating or 0) / 5 if task.rating else None
        admin_score = (task.admin_rating or 0) / 5 if task.admin_rating else None
        if user_score is not None and admin_score is not None:
            return (user_score + admin_score) / 2
        if user_score is not None:
            return user_score
        if admin_score is not None:
            return admin_score
        return 0

    overall_percent = 0
    if total_assigned > 0:
        overall_percent = round(sum(task_score(t) for t in all_one2ones) / total_assigned * 100, 2)

    return render_template(
        "member_detail.html",
        user=user,
        one2ones=all_one2ones,
        completed_ones=completed_tasks,
        total_assigned=total_assigned,
        completed_count=completed_count,
        pending_count=pending_count,
        avg_user_rating=avg_user_rating,
        avg_admin_rating=avg_admin_rating,
        overall_percent=overall_percent,
        point_completion_map=point_completion_map,
        now=datetime.utcnow(),
    )

@app.route("/user/dashboard")
@login_required
def user_dashboard():
    month = request.args.get("month") or datetime.now().strftime("%Y-%m")
    
    # Get ALL pending one-to-ones (regardless of month) - these are most important
    pending_tasks = (
        OneToOne.query.filter_by(user_id=current_user.id, status="PENDING")
        .order_by(OneToOne.due_date.asc())
        .all()
    )
    
    # Get completed one-to-ones for the current month
    current_month_completed = (
        OneToOne.query.filter_by(user_id=current_user.id, month=month, status="DONE")
        .order_by(OneToOne.due_date.asc())
        .all()
    )
    
    # Get past completed one-to-ones from all other months
    past_tasks = (
        OneToOne.query.filter_by(user_id=current_user.id, status="DONE")
        .filter(OneToOne.month != month)
        .order_by(OneToOne.due_date.desc())
        .all()
    )
    
    return render_template("user_dashboard.html", 
                         pending_tasks=pending_tasks,
                         current_month_completed=current_month_completed,
                         past_tasks=past_tasks,
                         month=month)


@app.route("/user/complete/<int:task_id>", methods=["POST"])
@login_required
def user_complete(task_id):
    task = OneToOne.query.get_or_404(task_id)
    if task.user_id != current_user.id:
        flash("Not allowed", "danger")
        return redirect(url_for("user_dashboard"))

    completion_comment = request.form.get("completion_comment", "").strip()
    difficulties_comment = request.form.get("difficulties_comment", "").strip()
    rating_str = request.form.get("rating", "").strip()

    # Server-side validation for rating
    try:
        rating = int(rating_str) if rating_str else None
        if rating is not None and (rating < 1 or rating > 5):
            flash("Invalid rating. Please select a rating between 1-5.", "danger")
            return redirect(url_for("user_dashboard"))
    except ValueError:
        flash("Invalid rating format.", "danger")
        return redirect(url_for("user_dashboard"))

    # Server-side spam detection
    spam_words = [
        'fuck', 'shit', 'damn', 'bitch', 'asshole', 'bastard', 'crap', 'piss',
        'dick', 'cock', 'pussy', 'tits', 'boobs', 'ass', 'fag', 'nigger',
        'spam', 'scam', 'viagra', 'casino', 'lottery', 'winner', 'free money',
        'hack', 'crack', 'warez', 'porn', 'sex', 'xxx', 'nsfw'
    ]

    all_text = (completion_comment + " " + difficulties_comment).lower()
    has_spam = any(word in all_text for word in spam_words)

    if has_spam:
        flash("Your submission contains inappropriate content. Please revise and try again.", "danger")
        return redirect(url_for("user_dashboard"))

    # Validate required fields
    if not completion_comment:
        flash("Please provide details about what was accomplished.", "danger")
        return redirect(url_for("user_dashboard"))

    # Collect point-wise completion data
    point_completion_data = {}
    if task.task_points:
        points = task.task_points.split(',')
        for idx, point in enumerate(points):
            completed_val = request.form.get(f"point_completed_{idx}", "").strip()
            is_checked = request.form.get("point_completed") and str(idx) in request.form.getlist("point_completed")
            
            point_data = {
                "completed": int(completed_val) if completed_val and completed_val.isdigit() else None,
                "is_done": is_checked
            }
            point_completion_data[str(idx)] = point_data
    
    task.completion_comment = completion_comment
    task.difficulties_comment = difficulties_comment
    task.rating = rating
    task.point_completion = json.dumps(point_completion_data) if point_completion_data else None
    task.status = "DONE"
    task.completed_at = datetime.utcnow()
    db.session.commit()
    flash("1:1 marked as done", "success")
    return redirect(url_for("user_dashboard"))



# perform migration immediately when module is imported
# this ensures the new column exists before any route handlers run
with app.app_context():
    create_tables_and_seed()

if __name__ == "__main__":
    # calling again in case server is started directly, though it already ran above
    with app.app_context():
        create_tables_and_seed()
    app.run(debug=True)
