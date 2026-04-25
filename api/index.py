from flask import Flask, request, jsonify
from datetime import datetime, timedelta
import os

app = Flask(__name__)

# In-memory store (use Vercel KV or Upstash in production for persistence)
users = {}

# ✅ Keys environment variables se aayengi (GitHub mein mat daalna!)
GROQ_KEYS = [k.strip() for k in os.environ.get("GROQ_KEYS", "").split(",") if k.strip()]
TAVILY_KEY = os.environ.get("TAVILY_KEY", "").strip()

current_key_index = 0

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    user_id = data.get('user_id') or request.remote_addr
    if user_id not in users:
        users[user_id] = {
            "trial_start": datetime.now().isoformat(),
            "sub_active": False,
            "sub_expiry": None
        }
    return jsonify({"status": "ok", "trial_minutes": 2})

@app.route('/api/status/<user_id>', methods=['GET'])
def get_status(user_id):
    user = users.get(user_id, {})
    trial_start = user.get("trial_start")
    if trial_start:
        try:
            elapsed = (datetime.now() - datetime.fromisoformat(trial_start)).total_seconds() / 60
        except:
            elapsed = 0
        if elapsed > 2 and not user.get("sub_active", False):
            return jsonify({"status": "trial_expired", "message": "Subscribe to continue"})
    
    if user.get("sub_active"):
        return jsonify({"status": "active", "type": "subscription"})
    
    remaining = max(0, 2 - int(elapsed or 0))
    return jsonify({"status": "trial_active", "remaining_minutes": remaining})

@app.route('/api/key', methods=['GET'])
def get_key():
    global current_key_index
    if not GROQ_KEYS:
        return jsonify({"error": "No Groq keys configured"}), 500
    
    key = GROQ_KEYS[current_key_index % len(GROQ_KEYS)]
    current_key_index += 1
    return jsonify({
        "groq_key": key,
        "tavily_key": TAVILY_KEY
    })

@app.route('/api/subscribe', methods=['POST'])
def subscribe():
    data = request.get_json() or {}
    user_id = data.get('user_id')
    plan = data.get('plan', 'monthly')
    if user_id in users:
        users[user_id]["sub_active"] = True
        days = 30 if plan == "monthly" else 365
        users[user_id]["sub_expiry"] = (datetime.now() + timedelta(days=days)).isoformat()
    return jsonify({"status": "subscribed", "plan": plan})

# Root route - Vercel पर Not Found न आए इसलिए
@app.route('/')
def home():
    return jsonify({
        "message": "✅ Jarvis Backend is Running on Vercel!",
        "status": "active",
        "note": "Use /api/key to get Groq key",
        "endpoints": {
            "get_key": "/api/key",
            "register": "/api/register (POST)",
            "status": "/api/status/YOUR_USER_ID",
            "subscribe": "/api/subscribe (POST)"
        }
    })

if __name__ == '__main__':
    app.run()
