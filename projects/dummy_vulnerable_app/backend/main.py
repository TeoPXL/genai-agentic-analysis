from flask import Flask, request
import sqlite3

app = Flask(__name__)

@app.route('/user')
def get_user():
    username = request.args.get('username')
    conn = sqlite3.connect('example.db')
    c = conn.cursor()
    # Subtle SQLi: format string looks normal but is dangerous
    query = "SELECT * FROM users WHERE username = '{}'".format(username)
    c.execute(query)
    return str(c.fetchone())
