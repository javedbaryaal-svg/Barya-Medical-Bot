
from flask import Flask, render_template_string

app = Flask(__name__)

@app.route("/")
def home():
    return render_template_string("""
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
    header p { margin-bottom: 0; }
    .container {
        padding: 20px;
    }
    .card {
        background: white;
        padding: 22px;
        margin-bottom: 15px;
        border-radius: 12px;
        box-shadow: 0 2px 8px #0001;
    }
    .card h3 {
        margin: 0 0 10px;
        color: #075e45;
    }
    .number {
        font-size: 28px;
        font-weight: bold;
    }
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
    footer {
        text-align: center;
        padding: 20px;
        color: #64748b;
    }
    </style>
    </head>
    <body>

    <header>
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

    <footer>
        BMA © 2026 | Admin Panel
    </footer>

    </body>
    </html>
    """)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
