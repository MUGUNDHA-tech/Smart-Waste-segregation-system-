from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from pymongo import MongoClient
from flask import send_file
import pandas as pd
import io
import serial, time, datetime

app = Flask(__name__)
app.secret_key = "yourSecretKey"

# ----- MONGODB -----
client = MongoClient("mongodb://localhost:27017/")
db = client["wasteDB"]
user_collection = db["users"]
collection = db["detections"]
@app.route("/export")
def export_excel():
    try:
        data = list(collection.find())
        if not data:
            return "No data to export."

        # Convert to DataFrame
        df = pd.DataFrame(data)

        # Drop MongoDB Object ID if needed
        if "_id" in df.columns:
            df.drop(columns=["_id"], inplace=True)

        # Create Excel in memory
        excel_file = io.BytesIO()
        df.to_excel(excel_file, index=False, sheet_name="Detection Report")
        excel_file.seek(0)

        return send_file(
            excel_file,
            download_name="Waste_Report.xlsx",
            as_attachment=True,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    except Exception as e:
        return str(e)

# ----- ARDUINO SERIAL -----
arduino = serial.Serial('COM4', 9600, timeout=1)
time.sleep(2)

# Waste counter
counter = {"DRY": 0, "METAL": 0, "EMPTY": 0}
dry_keywords = ["dry", "paper", "plastic"]
metal_keywords = ["metal", "iron", "steel"]

# -------- AUTHENTICATION --------

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        user = user_collection.find_one({"username": username})
        if user and check_password_hash(user["password"], password):
            session["user"] = username
            return redirect(url_for("home"))
        return render_template("login.html", message="Invalid Username or Password")
    return render_template("login.html")

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        password = generate_password_hash(request.form["password"])

        if user_collection.find_one({"username": username}):
            return render_template("signup.html", message="Username already exists")

        user_collection.insert_one({"username": username, "password": password})
        return redirect(url_for("login"))

    return render_template("signup.html")

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))

# ------------- DASHBOARD --------------
@app.route("/")
def home():
    if "user" not in session:
        return redirect(url_for("login"))

    try:
        data = arduino.readline().decode().strip().lower()
    except:
        data = ""

    classification = "Waiting..."
    if data != "":
        if any(k in data for k in dry_keywords):
            classification = "DRY"
            counter["DRY"] += 1
        elif any(k in data for k in metal_keywords):
            classification = "METAL"
            counter["METAL"] += 1
        else:
            classification = "EMPTY"
            counter["EMPTY"] += 1

        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        collection.insert_one({"type": classification, "time": now})

    # FORMAT DB DATA FOR TABLE
    data_list = []
    cursor = collection.find({}, {'_id': 0}).sort("_id", -1)
    for entry in cursor:
        data_list.append(entry)

    return render_template("index.html",
                           message=classification,
                           counter=counter,
                           data=data_list,
                           user=session["user"])

@app.route("/reset")
def reset():
    if "user" not in session:
        return redirect(url_for("login"))
    counter["DRY"] = 0
    counter["METAL"] = 0
    counter["EMPTY"] = 0
    collection.delete_many({})
    return redirect(url_for("home"))

@app.after_request
def add_header(response):
    if request.path == "/":
        response.headers["Refresh"] = "1"
    return response

if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)
