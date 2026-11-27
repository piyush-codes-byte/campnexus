
from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
import json
import uuid

app = Flask(__name__)
app.secret_key = "campnexus_local_secret_key"

# Create folders
os.makedirs("data", exist_ok=True)
os.makedirs("static/uploads", exist_ok=True)

# JSON files
files = {
    "users": "data/users.json",
    "academics": "data/subjects.json",
    "library": "data/books.json",
    "announcements": "data/notices.json",
    "forums": "data/forums.json",
    "resources": "data/resources.json"
}


# Read JSON file
def read_data(name):
    path = files[name]

    if not os.path.exists(path):
        with open(path, "w") as f:
            json.dump([], f)

    with open(path, "r") as f:
        return json.load(f)


# Save JSON file
def save_data(name, data):
    with open(files[name], "w") as f:
        json.dump(data, f, indent=4)


# Create default admin
users = read_data("users")

if not any(u["username"] == "admin" for u in users):
    users.append({
        "username": "admin",
        "password": generate_password_hash("Admin@12345"),
        "role": "admin"
    })
    save_data("users", users)


# Home and all main sections
@app.route("/")
def home():
    page = request.args.get("page", "home")

    if page not in files and page not in ["home", "subject"]:
        page = "home"

    data = []

    if page in files and page != "users":
        data = read_data(page)

    # Search
    search = request.args.get("search", "").lower()

    if search:
        data = [
            item for item in data
            if search in json.dumps(item).lower()
        ]

    return render_template(
        "index.html",
        page=page,
        data=data,
        user=session.get("user"),
        role=session.get("role")
    )


# Student registration
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        users = read_data("users")

        if not username or len(password) < 8:
            return "Enter a username and password of at least 8 characters."

        if any(u["username"].lower() == username.lower() for u in users):
            return "Username already exists."

        users.append({
            "username": username,
            "password": generate_password_hash(password),
            "role": "student"
        })

        save_data("users", users)

        return redirect(url_for("login"))

    return render_template(
        "index.html",
        page="register",
        data=[],
        user=session.get("user"),
        role=session.get("role")
    )


# Login
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        users = read_data("users")

        for user in users:
            if (user["username"] == username and
                    check_password_hash(user["password"], password)):

                session.clear()
                session["user"] = username
                session["role"] = user["role"]

                return redirect(url_for("home"))

        return "Invalid username or password."

    return render_template(
        "index.html",
        page="login",
        data=[],
        user=session.get("user"),
        role=session.get("role")
    )


# Logout
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# Open individual subject
@app.route("/subject/<subject_id>")
def subject(subject_id):

    subjects = read_data("academics")

    selected = next(
        (s for s in subjects if s["id"] == subject_id),
        None
    )

    if selected is None:
        return "Subject not found.", 404

    resources = read_data("resources")

    subject_resources = [
        r for r in resources
        if r.get("subject_id") == subject_id
    ]

    return render_template(
        "index.html",
        page="subject",
        subject=selected,
        data=subject_resources,
        user=session.get("user"),
        role=session.get("role")
    )


# Add information to modules
@app.route("/add/<kind>", methods=["POST"])
def add(kind):

    if "user" not in session:
        return redirect(url_for("login"))

    if kind not in files or kind == "users":
        return "Invalid section.", 404

    # Only students can create forum posts.
    # Other sections are managed by admin.
    if kind != "forums" and session.get("role") != "admin":
        return "Admin access required.", 403

    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()

    if not title:
        return "Title is required."

    item = {
        "id": str(uuid.uuid4()),
        "title": title,
        "description": description,
        "author": session["user"]
    }

    # Academic subject
    if kind == "academics":
        item["subject_code"] = request.form.get("code", "")
        item["semester"] = request.form.get("semester", "")

    # Library book
    elif kind == "library":
        item["author_name"] = request.form.get("author", "")
        item["copies"] = request.form.get("copies", "1")

    # Resource PDF
    elif kind == "resources":
        file = request.files.get("document")

        if not file or not file.filename.lower().endswith(".pdf"):
            return "Please select a PDF file."

        filename = secure_filename(file.filename)

        if not filename:
            return "Invalid filename."

        filename = str(uuid.uuid4()) + "_" + filename
        file.save(os.path.join("static/uploads", filename))

        item["filename"] = filename

    data = read_data(kind)
    data.append(item)
    save_data(kind, data)

    return redirect(url_for("home", page=kind))


# Upload PDF inside a particular subject
@app.route("/upload/<subject_id>", methods=["POST"])
def upload(subject_id):

    if session.get("role") != "admin":
        return "Admin access required.", 403

    subjects = read_data("academics")

    if not any(s["id"] == subject_id for s in subjects):
        return "Subject not found.", 404

    file = request.files.get("document")
    title = request.form.get("title", "").strip()

    if not file or not file.filename:
        return "Please select a file."

    if not file.filename.lower().endswith(".pdf"):
        return "Only PDF files are allowed."

    filename = secure_filename(file.filename)

    if not filename:
        return "Invalid filename."

    filename = str(uuid.uuid4()) + "_" + filename

    file.save(os.path.join("static/uploads", filename))

    resources = read_data("resources")

    resources.append({
        "id": str(uuid.uuid4()),
        "subject_id": subject_id,
        "title": title if title else file.filename,
        "filename": filename,
        "author": session["user"]
    })

    save_data("resources", resources)

    return redirect(url_for("subject", subject_id=subject_id))


# Delete information
@app.route("/delete/<kind>/<item_id>")
def delete(kind, item_id):

    if session.get("role") != "admin":
        return "Admin access required.", 403

    if kind not in files or kind == "users":
        return "Invalid section.", 404

    data = read_data(kind)

    item = next((x for x in data if x["id"] == item_id), None)

    if item is None:
        return "Item not found.", 404

    # Delete uploaded PDF from disk
    if item.get("filename"):
        path = os.path.join("static/uploads", item["filename"])

        if os.path.exists(path):
            os.remove(path)

    data = [x for x in data if x["id"] != item_id]
    save_data(kind, data)

    # Return to subject if deleting its resource
    if kind == "resources" and item.get("subject_id"):
        return redirect(
            url_for("subject", subject_id=item["subject_id"])
        )

    return redirect(url_for("home", page=kind))


if __name__ == "__main__":
    app.run(debug=True)
