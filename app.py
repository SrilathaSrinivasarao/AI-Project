from flask import Flask, render_template
import mysql.connector

app = Flask(__name__)

@app.route('/')
def index():
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="#Sri2latha",
        database="attendanceDB"
    )
    cursor = db.cursor()
    cursor.execute("SELECT * FROM attendance ORDER BY date DESC, time DESC")
    records = cursor.fetchall()
    db.close()
    return render_template('index.html', records=records)

if __name__ == '__main__':
    app.run(debug=True)