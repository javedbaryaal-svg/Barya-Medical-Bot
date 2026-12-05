
import os
from flask import (
    Flask, render_template_string, request,
    redirect, session, url_for
)

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

LOGIN_PAGE = """
<!DOCTYPE html>
<html>
<head>
<title>BMA Admin Login</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body {
    font-family: Arial, sans-serif;
    background: #f1f5f9;
    display: flex;
    justify-content: center;
    align-items: center;
    min-height: 100vh;
    margin: 0;
}
.box {
    background: white;
    padding: 30px;
    border-radius: 14px;
    width: 85%;
    max-width: 360px;
    text-align: center;
}
h2 { color: #075e45; }
input, button {
    width: 100%;
    padding: 13px;
    margin-top: 12px;
    box-sizing: border-box;
    border-radius: 8px;
}
input { border: 1px solid #cbd5e1; }
button {
    background: #075e45;
    color: white;
    border: none;
    font-weight: bold;
}
.error { color: red; }
</style>
</head>
<body>
<div class="box">
<h2>BARYA MEDICAL ACADEMY</h2>
<p>Admin Login</p>
<form method="POST">
<input type="password" name="password"
placeholder="Enter Admin Password" required>
<button type="submit">Login</button>
</form>
<p class="error">{{ error }}</p>
</div>
</body>
</html>
"""

DASHBOARD = """
<!DOCTYPE html>
<html>
<head>
<title>BMA Admin Panel</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: #f1f5f9;
    color: #1e293b;
}
header {
    background: #075e45;
    color: white;
    padding: 25px 20px;
}
header h1 { margin: 0; }
.container { padding: 20px; }
.card {
    background: white;
    padding: 22px;
    margin-bottom: 15px;
    border-radius: 12px;
    box-shadow: 0 2px 8px #0001;
}
.card h3 { color: #075e45; }
.number { font-size: 28px; font-weight: bold; }
.menu {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
}
.menu a {
    background: white;
    padding: 20px 10px;
    text-align: center;
    border-radius: 12px;
    text-decoration: none;
    color: #075e45;
    font-weight: bold;
}
.logout {
    color: white;
    float: right;
}
footer {
    text-align: center;
    padding: 20px;
    color: #64748b;
}
</style>
</head>
<body>
<header>
<a class="logout" href="/logout">Logout</a>
<h1>BARYA MEDICAL ACADEMY</h1>
<p>Admin Management Panel</p>
</header>
<div class="container">
<div class="card">
<h3>Welcome Admin</h3>
<p>Welcome to BMA Management System</p>
</div>
<div class="card">
<h3>Total Students</h3>
<div class="number">0</div>
</div>
<div class="card">
<h3>Total MCQs</h3>
<div class="number">0</div>
</div>
<div class="card">
<h3>Active Quizzes</h3>
<div class="number">0</div>
</div>
<h3>Management Sections</h3>
<div class="menu">
<a href="/students">Students</a>
<a href="/mcqs">MCQ Management</a>
<a href="/quizzes">Quiz Management</a>
<a href="/results">Results</a>
</div>
</div>
<footer>BMA © 2026 | Admin Panel</footer>
</body>
</html>
"""

@app.route("/", methods=["GET", "POST"])
def home():
    if not ADMIN_PASSWORD or not app.secret_key:
        return "Admin security variables are not configured.", 503

    if session.get("admin_logged_in"):
        return render_template_string(DASHBOARD)

    error = ""
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session.clear()
            session["admin_logged_in"] = True
            return redirect(url_for("home"))
        error = "Incorrect password"

    return render_template_string(LOGIN_PAGE, error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
