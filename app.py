
from flask import Flask, render_template, request, redirect, url_for, flash, session
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)

app.secret_key = os.getenv("FLASK_SECRET_KEY")


# MySQL Database Configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": os.getenv("DB_NAME")
}


# Database Connection
def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


# Login Required Decorator
def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login first.", "warning")
            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper


# Home Page
@app.route("/")
def home():
    return render_template("home.html")


# About Page
@app.route("/about")
def about():
    return render_template("about.html")


# Contact Page
@app.route("/contact", methods=["GET", "POST"])
def contact():

    if request.method == "POST":
        name = request.form["name"]
        message = request.form["message"]

        if not name.strip() or not message.strip():
            flash("Please fill in all fields.", "danger")
        else:
            flash("Thank you! Your message has been received.", "success")

        return redirect(url_for("contact"))

    return render_template("contact.html")


# Registration Page
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form["username"].strip()
        email = request.form["email"].strip()
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if not username or not email or not password:
            flash("Please fill in all fields.", "danger")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("register"))

        if len(password) < 6:
            flash("Password must contain at least 6 characters.", "danger")
            return redirect(url_for("register"))

        db = None
        cursor = None

        try:
            db = get_db_connection()
            cursor = db.cursor()

            cursor.execute(
                "SELECT id FROM users WHERE email = %s",
                (email,)
            )

            if cursor.fetchone():
                flash("Email already registered. Please login.", "warning")
                return redirect(url_for("login"))

            hashed_password = generate_password_hash(password)

            cursor.execute(
                "INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
                (username, email, hashed_password)
            )

            db.commit()

            flash("Registration successful! Please login.", "success")
            return redirect(url_for("login"))

        except Error as e:
            flash("Registration failed. Please try again.", "danger")
            print("Database error:", e)

        finally:
            if cursor:
                cursor.close()
            if db and db.is_connected():
                db.close()

    return render_template("register.html")


# Login Page
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"].strip()
        password = request.form["password"]

        db = None
        cursor = None

        try:
            db = get_db_connection()
            cursor = db.cursor(dictionary=True)

            cursor.execute(
                "SELECT * FROM users WHERE email = %s",
                (email,)
            )

            user = cursor.fetchone()

            if user and check_password_hash(user["password"], password):

                session["user_id"] = user["id"]
                session["username"] = user["username"]

                flash("Login successful! Welcome.", "success")
                return redirect(url_for("dashboard"))

            flash("Invalid email or password.", "danger")

        except Error as e:
            flash("Unable to login. Please try again.", "danger")
            print("Database error:", e)

        finally:
            if cursor:
                cursor.close()
            if db and db.is_connected():
                db.close()

    return render_template("login.html")


# Forgot Password Page
@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():

    if request.method == "POST":

        email = request.form["email"].strip()
        new_password = request.form["new_password"]
        confirm_password = request.form["confirm_password"]

        if new_password != confirm_password:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("forgot_password"))

        if len(new_password) < 6:
            flash("Password must contain at least 6 characters.", "danger")
            return redirect(url_for("forgot_password"))

        db = None
        cursor = None

        try:
            db = get_db_connection()
            cursor = db.cursor()

            cursor.execute(
                "SELECT id FROM users WHERE email = %s",
                (email,)
            )

            user = cursor.fetchone()

            if not user:
                flash("Email address not found.", "danger")
                return redirect(url_for("forgot_password"))

            hashed_password = generate_password_hash(new_password)

            cursor.execute(
                "UPDATE users SET password = %s WHERE email = %s",
                (hashed_password, email)
            )

            db.commit()

            flash("Password updated successfully! Please login.", "success")
            return redirect(url_for("login"))

        except Error as e:
            flash("Unable to reset password.", "danger")
            print("Database error:", e)

        finally:
            if cursor:
                cursor.close()
            if db and db.is_connected():
                db.close()

    return render_template("forgot_password.html")


# Dashboard Page
@app.route("/dashboard")
@login_required
def dashboard():

    db = None
    cursor = None

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            "SELECT id, title, content, created_at FROM notes WHERE user_id = %s ORDER BY id DESC",
            (session["user_id"],)
        )

        notes = cursor.fetchall()

        return render_template("dashboard.html", notes=notes)

    except Error as e:
        flash("Unable to load notes.", "danger")
        print("Database error:", e)
        return redirect(url_for("home"))

    finally:
        if cursor:
            cursor.close()
        if db and db.is_connected():
            db.close()


# Add Note
@app.route("/add-note", methods=["GET", "POST"])
@login_required
def add_note():

    if request.method == "POST":

        title = request.form["title"].strip()
        content = request.form["content"].strip()

        if not title or not content:
            flash("Please enter both title and content.", "danger")
            return redirect(url_for("add_note"))

        db = None
        cursor = None

        try:
            db = get_db_connection()
            cursor = db.cursor()

            cursor.execute(
                "INSERT INTO notes (user_id, title, content) VALUES (%s, %s, %s)",
                (session["user_id"], title, content)
            )

            db.commit()

            flash("Note added successfully!", "success")
            return redirect(url_for("dashboard"))

        except Error as e:
            flash("Unable to add note.", "danger")
            print("Database error:", e)

        finally:
            if cursor:
                cursor.close()
            if db and db.is_connected():
                db.close()

    return render_template("add_note.html")


# Edit Note
@app.route("/edit-note/<int:note_id>", methods=["GET", "POST"])
@login_required
def edit_note(note_id):

    db = None
    cursor = None

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        if request.method == "POST":

            title = request.form["title"].strip()
            content = request.form["content"].strip()

            if not title or not content:
                flash("Please enter both title and content.", "danger")
                return redirect(url_for("edit_note", note_id=note_id))

            cursor.execute(
                "UPDATE notes SET title = %s, content = %s WHERE id = %s AND user_id = %s",
                (title, content, note_id, session["user_id"])
            )

            db.commit()

            if cursor.rowcount == 0:
                flash("Note not found.", "warning")
            else:
                flash("Note updated successfully!", "success")

            return redirect(url_for("dashboard"))

        cursor.execute(
            "SELECT * FROM notes WHERE id = %s AND user_id = %s",
            (note_id, session["user_id"])
        )

        note = cursor.fetchone()

        if not note:
            flash("Note not found.", "warning")
            return redirect(url_for("dashboard"))

        return render_template("edit_note.html", note=note)

    except Error as e:
        flash("Unable to edit note.", "danger")
        print("Database error:", e)
        return redirect(url_for("dashboard"))

    finally:
        if cursor:
            cursor.close()
        if db and db.is_connected():
            db.close()


# Delete Note
@app.route("/delete-note/<int:note_id>", methods=["POST"])
@login_required
def delete_note(note_id):

    db = None
    cursor = None

    try:
        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute(
            "DELETE FROM notes WHERE id = %s AND user_id = %s",
            (note_id, session["user_id"])
        )

        db.commit()

        if cursor.rowcount > 0:
            flash("Note deleted successfully!", "success")
        else:
            flash("Note not found.", "warning")

    except Error as e:
        flash("Unable to delete note.", "danger")
        print("Database error:", e)

    finally:
        if cursor:
            cursor.close()
        if db and db.is_connected():
            db.close()

    return redirect(url_for("dashboard"))


# Logout
@app.route("/logout")
def logout():

    session.clear()

    flash("You have logged out successfully.", "success")

    return redirect(url_for("login"))


# Run Application
if __name__ == "__main__":
    app.run(debug=True)
