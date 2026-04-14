from flask import Flask, render_template, request, redirect, url_for
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

DB_CONFIG = {
    "dbname": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 5432)),
}

SCHEMA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "flights.sql")

searched = False
departure_date_1 = ""
departure_date_2 = ""

def get_db():
    return psycopg2.connect(**DB_CONFIG)

# use flights.sql to initialize data in database, run with --init-db flag
def init_db():
    with open(SCHEMA_FILE, "r") as f:
        sql = f.read()
    conn = get_db()
    cur = conn.cursor()
    cur.execute(sql)
    conn.commit()
    cur.close()
    conn.close()
    print("Database initialized from schema.sql")

# Home page
@app.route('/')
def index():
    return render_template('index.html', searched=searched)

# Search for a flight
@app.route('/search')
def search():
    conn = psycopg2.connect(**DB_CONFIG)
    searched = True
    source_code = request.args.get('source_code')
    destination_code = request.args.get('destination_code')
    departure_date_1 = request.args.get('departure_date_1')
    departure_date_2 = request.args.get('departure_date_2')
    cur = conn.cursor()
    cur.execute('''SELECT fs.flight_number, f.departure_date, fs.origin_code, fs.dest_code, fs.departure_time
                FROM FlightService fs JOIN Flight f ON fs.flight_number = f.flight_number
                WHERE fs.origin_code = %s 
                    AND fs.dest_code = %s 
                    AND f.departure_date BETWEEN %s AND %s''',
                (source_code, destination_code, departure_date_1, departure_date_2))
    data = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('index.html', data=data, searched=searched, departure_date_1=departure_date_1, departure_date_2=departure_date_2)

#Check availability on one flight
@app.route('/check', methods=['GET', 'POST'])
def check():
    conn = get_db()
    cur = conn.cursor()

    flight_number = request.args.get('flight_number')
    departure_date = request.args.get('departure_date')
    departure_date_1 = request.args.get('departure_date_1')
    departure_date_2 = request.args.get('departure_date_2')
    
    cur.execute('''SELECT f.flight_number, f.departure_date, fs.origin_code,
                fs.dest_code, fs.departure_time, fs.duration,
                a.capacity, COUNT(DISTINCT b.pid) as total_passengers
                FROM FlightService fs 
                    JOIN Flight f ON fs.flight_number = f.flight_number
                    JOIN Aircraft a on f.plane_type = a.plane_type
                    LEFT OUTER JOIN Booking b on fs.flight_number = b.flight_number AND f.departure_date = b.departure_date
                WHERE fs.flight_number = %s 
                    AND f.departure_date = %s
                GROUP BY f.flight_number, f.departure_date, fs.origin_code,
                fs.dest_code, fs.departure_time, fs.duration, a.capacity;''',
                (flight_number, departure_date))

    data = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('flight_info.html', data=data, departure_date_1 = departure_date_1, departure_date_2 = departure_date_2)

if __name__ == "__main__":
    import sys
    if "--init-db" in sys.argv:
        init_db()
    app.run(debug=True)