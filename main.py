import os
import sqlite3
import uuid

import requests

from flask import Flask, render_template, request, redirect, url_for
from werkzeug.utils import secure_filename

app = Flask(__name__)

DB_NAME = "portfolios.db"


# 🪜 Задание 4 — создание БД и таблицы
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS portfolio (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uuid TEXT UNIQUE,
            name TEXT,
            bio TEXT,
            github TEXT,
            telegram TEXT,
            avatar TEXT,
            skills TEXT
        )
    """)

    conn.commit()
    conn.close()


def test_user():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute(
        "SELECT 1 FROM portfolio WHERE uuid = ?",
        ("123",)
    )

    if cursor.fetchone() is None:
        cursor.execute(
            """
            INSERT INTO portfolio (
                uuid, name, bio, github, telegram, avatar, skills
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "123",
                "Даниил Орлов",
                "Frontend-разработчик",
                "github",
                "telegram",
                "placeholder.png",
                "Python"
            )
        )

    conn.commit()
    conn.close()


@app.route('/generate', methods=['POST'])
def generate():
    form = request.form
    avatar = request.files.get('avatar')

    uid = str(uuid.uuid4())

    name = form['name']
    bio = form['bio']
    skills = form.get('skills', '')
    telegram = form.get('telegram', '')

    github = form.get('github', '').strip()
    github = github.replace('https://github.com/', '').replace('/', '')

    avatar_filename = ''

    if avatar and avatar.filename:
        filename = secure_filename(f'{uid}_{avatar.filename}').lower()  # <-- added .lower()
        avatar.save(f'static/uploads/{filename}')
        avatar_filename = filename
    connection = sqlite3.connect('portfolios.db')
    cursor = connection.cursor()

    cursor.execute(
        '''
        INSERT INTO portfolio (
            uuid, name, bio, github, telegram, avatar, skills
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ''',
        (
            uid,
            name,
            bio,
            github,
            telegram,
            avatar_filename,
            skills
        )
    )

    connection.commit()
    connection.close()

    return redirect(url_for('all_portfolios'))



@app.route('/form')
def form():
    return render_template('form.html')

@app.route("/portfolio/<uuid>")
def view_portfolio(uuid):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM portfolio WHERE uuid = ?",
        (uuid,)
    )
    user = cursor.fetchone()
    conn.close()

    if not user:
        return "Портфолио не найдено", 404

    # навыки -> список
    skills = [s.strip() for s in user["skills"].split(",") if s.strip()]

    # GitHub проекты
    projects = []
    if user["github"]:
        try:
            import requests
            url = f"https://api.github.com/users/{user['github']}/repos"
            response = requests.get(url)

            if response.ok:
                for repo in response.json()[:6]:
                    projects.append({
                        "title": repo["name"],
                        "description": repo["description"] or "Без описания",
                        "link": repo["html_url"]
                    })
        except Exception as e:
            print("GitHub error:", e)

    return render_template(
        "portfolio_template.html",
        name=user["name"],
        bio=user["bio"],
        avatar=user["avatar"],
        telegram=user["telegram"],
        skills=skills,
        projects=projects
    )


@app.route('/')
def all_portfolios():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('SELECT uuid, name, avatar, bio, skills FROM portfolio')
    raw_data = c.fetchall()
    conn.close()

    filter_skill = request.args.get('skill')
    filter_skill = filter_skill.lower() if filter_skill else None

    portfolios = []

    for uuid, name, avatar, bio, skills_str in raw_data:
        skills = [s.strip() for s in skills_str.split(',') if s.strip()]
        skills_lower = [s.lower() for s in skills]

        if filter_skill is None or filter_skill in skills_lower:
            portfolios.append({
                'uuid': uuid,
                'name': name,
                'avatar': avatar,
                'bio': bio,
                'skills': skills
            })

    return render_template(
        'all_portfolios.html',
        portfolios=portfolios,
        tool_icons={
            "Python": "🐍",
            "HTML": "🌐",
            "Flask": "🍶",
            "CSS": "🎨",
            "JavaScript": "✨"
        },
        current_skill=filter_skill or ''
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
