from flask import render_template, flash, redirect, url_for, request, abort
from flask_login import current_user, login_user, logout_user, login_required
from app import app, db
from app.models import User, Post
from app.forms import LoginForm, RegistrationForm, PostForm, EditProfileForm, EmptyForm
import sqlalchemy as sa

@app.route("/", methods=["GET", "POST"])
@app.route("/index", methods=["GET", "POST"])
@login_required
def index():
    form = PostForm()
    if form.validate_on_submit():
        post = Post(body=form.post.data, author=current_user)
        db.session.add(post)
        db.session.commit()
        flash("Posted.")
        return redirect(url_for("index"))

    posts = Post.query.order_by(Post.timestamp.desc()).all()
    return render_template("index.html", title="Home", form=form, posts=posts)

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is None or not user.check_password(form.password.data):
            flash("Invalid username or password")
            return redirect(url_for("login"))
        login_user(user, remember=form.remember_me.data)
        next_page = request.args.get("next")
        return redirect(next_page or url_for("index"))
    return render_template("login.html", title="Sign In", form=form)

@app.route("/logout")
def logout():
    logout_user()
    return redirect(url_for("login"))


@app.route("/edit_profile", methods=["GET", "POST"])
@login_required
def edit_profile():
    form = EditProfileForm()
    if form.validate_on_submit():
        current_user.username = form.username.data
        current_user.about_me = form.about_me.data
        db.session.commit()
        flash("Your changes have been saved.")
        return redirect(url_for("edit_profile"))
    
    if request.method == "GET":
        form.username.data = current_user.username
        form.about_me.data = current_user.about_me
        return render_template("edit_profile.html", title="Edit Profile", form=form)

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash("Registration successful. Please sign in.")
        return redirect(url_for("login"))

    return render_template("register.html", title="Register", form=form)


@app.route("/users")
@login_required
def users():
    users = User.query.order_by(User.username.asc()).all()
    return render_template("users.html", title="Users", users=users)

@app.route("/user/<username>")
@login_required
def user(username):
    form = EmptyForm()
    u = User.query.filter_by(username=username).first_or_404()
    posts = db.session.scalars(u.posts.select().order_by(Post.timestamp.desc())).all()
    return render_template("user.html", title=u.username, user=u, posts=posts, form=form)

@app.route("/upload_avatar", methods=["GET", "POST"])
@login_required
def upload_avatar():
    return "Upload avatar page coming soon"

@app.route("/followers")
@login_required
def followers():
    return "Followers Page Coming Soon!"

@app.route("/following")
@login_required
def following():
    return "Following page coming soon."

@app.route("/follow/<username>", methods=["POST"])
@login_required
def follow(username):
    form = EmptyForm()
    if not form.validate_on_submit():
        abort(400)

    user = db.session.scalar(sa.select(User).where(User.username == username))
    if user is None:
        abort(404)
    if user == current_user:
        flash("You cannot follow yourself.")
        return redirect(url_for("user", username=username))

    current_user.follow(user)
    db.session.commit()
    flash(f"You are now following {username}!")
    return redirect(url_for("user", username=username))

@app.route("/unfollow/<username>", methods=["POST"])
@login_required
def unfollow(username):
    form = EmptyForm()
    if not form.validate_on_submit():
        abort(400)

    user = db.session.scalar(sa.select(User).where(User.username == username))
    if user is None:
        abort(404)
    if user == current_user:
        flash("You cannot unfollow yourself.")
        return redirect(url_for("user", username=username))

    current_user.unfollow(user)
    db.session.commit()
    flash(f"You stopped following {username}.")
    return redirect(url_for("user", username=username))