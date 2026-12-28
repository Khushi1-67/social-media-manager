
from flask import Flask, jsonify, render_template
import json
import csv

app = Flask(__name__)

def read_csv(filename):
    with open(f"reports/{filename}", "r") as file:
        return list(csv.DictReader(file))

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/dashboard")
def dashboard():
    with open("reports/kpis.json") as file:
        kpis = json.load(file)

    return jsonify({
        "kpis": kpis,
        "categories": read_csv("category_ranking.csv"),
        "days": read_csv("day_ranking.csv"),
        "hours": read_csv("hour_ranking.csv")
    })

if __name__ == "__main__":
    app.run(debug=True, port=5000)
