
@app.route("/dashboard")
@login_required
def dashboard():
    try:
        init_db()

        with db() as conn, conn.cursor() as cur:
            counts = {}

            tables = [
                ("books", "books"),
                ("chapters", "chapters"),
                ("students", "students"),
                ("mcqs", "mcqs"),
                ("quizzes", "quizzes"),
                ("results", "results"),
                ("payments", "payments")
            ]

            for table, key in tables:
                cur.execute(f"SELECT COUNT(*) AS n FROM {table}")
                counts[key] = cur.fetchone()["n"]

        body = """
        <section class=card>
            <h2>Welcome to BMA Management System</h2>
            <p class=small>Manage your academy from one place.</p>
        </section>

        <section class='grid'>
            {% for label,key in [
                ('Books','books'),
                ('Chapters','chapters'),
                ('Students','students'),
                ('MCQs','mcqs'),
                ('Quizzes','quizzes'),
                ('Results','results'),
                ('Payments','payments')
            ] %}
            <div class=card>
                <h3>{{label}}</h3>
                <div class=stat>{{counts[key]}}</div>
            </div>
            {% endfor %}
        </section>

        <section class=card>
            <h3>Management Sections</h3>
            <div class=grid>
                {% for label,endpoint in [
                    ('Books Management','books'),
                    ('Students Management','students'),
                    ('MCQ Bank','mcqs'),
                    ('Quiz Management','quizzes'),
                    ('Results','results'),
                    ('Payments','payments')
                ] %}
                <a class=menu href='{{url_for(endpoint)}}'>{{label}}</a>
                {% endfor %}
            </div>
        </section>
        """

        return page(body, counts=counts)

    except Exception as e:
        app.logger.exception("Dashboard database error")

        return page(
            """
            <section class=card>
                <h2>Database Connection Problem</h2>
                <p>{{message}}</p>
                <p class=small>
                    Please check Railway deployment logs.
                </p>
            </section>
            """,
            message=str(e)
        ), 500
