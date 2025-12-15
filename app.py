from flask import Flask, render_template, request
import pandas as pd
import os
import requests
from datetime import datetime

app = Flask(__name__)

DATA_FILE = "feedback.csv"
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

# ----------------- CSV INIT -----------------
def init_csv():
    if not os.path.exists(DATA_FILE):
        df = pd.DataFrame(columns=[
            "timestamp",
            "user_rating",
            "user_review",
            "ai_response",
            "ai_summary",
            "ai_action"
        ])
        df.to_csv(DATA_FILE, index=False)

# ----------------- OpenRouter LLM Call -----------------
def call_llm(prompt):
    if not OPENROUTER_API_KEY:
        return "⚠️ API key not configured."

    url = "https://openrouter.ai/api/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        # OpenRouter recommended headers
        "HTTP-Referer": "http://localhost:5000",
        "X-Title": "Fynd AI Feedback System"
    }

    payload = {
        "model": "mistralai/mistral-7b-instruct",
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.3
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        data = response.json()

        # ✅ Safe parsing
        if "choices" in data:
            return data["choices"][0]["message"]["content"]
        else:
            print("LLM Response Error:", data)
            return "⚠️ AI response unavailable."

    except Exception as e:
        print("LLM Exception:", e)
        return "⚠️ AI service error."

# ----------------- AI FUNCTIONS -----------------
def ai_user_response(review, rating):
    prompt = f"""
You are a polite customer support assistant.

User rating: {rating}
User review: {review}

Write a short, friendly response to the user.
"""
    return call_llm(prompt)

def ai_summary(review):
    prompt = f"""
Summarize the following customer review in ONE sentence:

{review}
"""
    return call_llm(prompt)

def ai_action(review):
    prompt = f"""
Based on the following review, suggest ONE recommended business action:

{review}
"""
    return call_llm(prompt)

# ----------------- ROUTES -----------------
@app.route("/", methods=["GET", "POST"])
def user_dashboard():
    init_csv()
    ai_reply = None

    if request.method == "POST":
        rating = request.form.get("rating")
        review = request.form.get("review")

        reply = ai_user_response(review, rating)
        summary = ai_summary(review)
        action = ai_action(review)

        df = pd.read_csv(DATA_FILE)
        df.loc[len(df)] = [
            datetime.now(),
            rating,
            review,
            reply,
            summary,
            action
        ]
        df.to_csv(DATA_FILE, index=False)

        ai_reply = reply

    return render_template("user.html", ai_reply=ai_reply)

@app.route("/admin")
def admin_dashboard():
    init_csv()
    df = pd.read_csv(DATA_FILE)
    records = df.to_dict(orient="records")
    return render_template("admin.html", records=records)

# ----------------- RUN -----------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
