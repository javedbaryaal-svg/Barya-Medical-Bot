
from flask import Flask, render_template_string

app = Flask(__name__)

@app.route("/")
def home():
    return render_template_string("""
    <html>
    <head>
        <title>BMA Admin Panel</title>
    </head>
    <body>
        <h1>Barya Medical Academy</h1>
        <h2>Admin Panel</h2>
        <p>Welcome to BMA Management System</p>

        <h3>Management</h3>
        <ul>
            <li>Students Management</li>
            <li>MCQ Management</li>
            <li>Quiz Management</li>
            <li>Results Management</li>
        </ul>
    </body>
    </html>
    """)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
