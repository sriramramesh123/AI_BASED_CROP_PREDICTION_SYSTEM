import sqlite3
import random
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash
from model import predict_crop, train_model
import os

app = Flask(__name__)
app.secret_key = "super_secret_key"

# Ensure dataset and model exist at startup
train_model()

DB_NAME = os.path.join(os.path.dirname(__file__), "database.db")

def init_db():
    """Initializes the database and creates tables if they don't exist."""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT UNIQUE NOT NULL,
                  password TEXT NOT NULL,
                  pin TEXT,
                  face_lock BOOLEAN DEFAULT 0)''')
                  
    # History table
    c.execute('''CREATE TABLE IF NOT EXISTS history
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  n REAL, p REAL, k REAL, temp REAL, humidity REAL, ph REAL, rainfall REAL,
                  predicted_crop TEXT,
                  profitability INTEGER,
                  timestamp TEXT,
                  FOREIGN KEY(user_id) REFERENCES users(id))''')
                  
    conn.commit()
    conn.close()

init_db()

@app.route('/')
def index():
    """Redirects to dashboard if logged in, else login."""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handles user login."""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute('SELECT id FROM users WHERE username = ? AND password = ?', (username, password))
        user = c.fetchone()
        conn.close()
        
        if user:
            session['user_id'] = user[0]
            session['username'] = username
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid credentials!", "error")
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Handles user registration."""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        try:
            c.execute('INSERT INTO users (username, password) VALUES (?, ?)', (username, password))
            conn.commit()
            flash("Registration successful! Please login.", "success")
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash("Username already exists!", "error")
        finally:
            conn.close()
            
    return render_template('register.html')

@app.route('/logout')
def logout():
    """Logs out the user."""
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    """Dashboard displaying weather, soil summary, and alerts."""
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    # Simulate weather and soil summary for the dashboard presentation
    weather_summary = {
        "temp": f"{random.randint(20, 35)}", 
        "humidity": f"{random.randint(40, 90)}", 
        "status": random.choice(["Sunny", "Cloudy", "Rainy"])
    }
    
    soil_summary = {
        "n": random.randint(20, 100), 
        "p": random.randint(20, 100), 
        "k": random.randint(20, 100), 
        "ph": round(random.uniform(5.5, 8.5), 1)
    }
    
    # Simulate Crop Health Alerts (UNIQUE FEATURE)
    alerts = []
    if int(weather_summary["temp"]) > 30:
        alerts.append("⚠️ High temperature may affect crop")
    if weather_summary["status"] == "Sunny" and int(weather_summary["humidity"]) < 50:
        alerts.append("💧 Low rainfall/humidity detected")
    if not alerts:
        alerts.append("✅ All conditions look optimal for current season.")
        
    return render_template('dashboard.html', username=session['username'], weather=weather_summary, soil=soil_summary, alerts=alerts)

@app.route('/predict', methods=['GET', 'POST'])
def predict():
    """Crop recommendation page with form inputs and AI prediction."""
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        try:
            n = float(request.form['n'])
            p = float(request.form['p'])
            k = float(request.form['k'])
            temp = float(request.form['temp'])
            humidity = float(request.form['humidity'])
            ph = float(request.form['ph'])
            rainfall = float(request.form['rainfall'])
            
            # Predict using AI model
            predicted_crop = predict_crop(n, p, k, temp, humidity, ph, rainfall)
            
            # Calculate random profitability score based on a simple logic
            profitability = random.randint(75, 98)
            
            # Save to history
            conn = sqlite3.connect(DB_NAME)
            c = conn.cursor()
            c.execute('''INSERT INTO history (user_id, n, p, k, temp, humidity, ph, rainfall, predicted_crop, profitability, timestamp)
                         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                      (session['user_id'], n, p, k, temp, humidity, ph, rainfall, predicted_crop, profitability, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            conn.commit()
            conn.close()
            
            explanation = f"This crop '{predicted_crop.capitalize()}' is highly suitable because current soil nutrients (N:{n}, P:{p}, K:{k}) and environmental conditions match its optimal growth requirements."
            
            return render_template('predict.html', 
                                   result=predicted_crop, 
                                   profitability=profitability, 
                                   explanation=explanation)
        except Exception as e:
            flash(f"Error predicting crop: {str(e)}", "error")
                               
    return render_template('predict.html')

@app.route('/settings', methods=['GET', 'POST'])
def settings():
    """Settings page for PIN and Face Lock toggle."""
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    if request.method == 'POST':
        pin = request.form.get('pin')
        face_lock = 1 if request.form.get('face_lock') == 'on' else 0
        c.execute('UPDATE users SET pin = ?, face_lock = ? WHERE id = ?', (pin, face_lock, session['user_id']))
        conn.commit()
        flash("Settings saved successfully!", "success")
        
    c.execute('SELECT pin, face_lock FROM users WHERE id = ?', (session['user_id'],))
    user_settings = c.fetchone()
    
    c.execute('SELECT id, username FROM users')
    all_users = c.fetchall()
    
    conn.close()
    
    return render_template('settings.html', pin=user_settings[0], face_lock=user_settings[1], all_users=all_users, current_username=session['username'])

@app.route('/history')
def history():
    """Displays user's prediction history."""
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('SELECT n, p, k, temp, humidity, ph, rainfall, predicted_crop, timestamp, profitability FROM history WHERE user_id = ? ORDER BY id DESC', (session['user_id'],))
    history_records = c.fetchall()
    conn.close()
    
    return render_template('history.html', history=history_records)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
