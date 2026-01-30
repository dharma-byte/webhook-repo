from flask import Flask, request, jsonify, render_template
from pymongo import MongoClient
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)

client = MongoClient(os.getenv("MONGO_URI"))
db = client.github_events
collection = db.events


@app.route("/webhook", methods=["POST"])
def github_webhook():
    data = request.json
    event_type = request.headers.get("X-GitHub-Event")

    if event_type == "push":
        event = {
            "request_id": data["after"],
            "author": data["pusher"]["name"],
            "action": "PUSH",
            "from_branch": "",
            "to_branch": data["ref"].split("/")[-1],
            "timestamp": datetime.utcnow().isoformat()
        }
        collection.insert_one(event)

    elif event_type == "pull_request":
        pr = data["pull_request"]

        if data["action"] == "opened":
            action_type = "PULL_REQUEST"
        elif data["action"] == "closed" and pr["merged"]:
            action_type = "MERGE"
        else:
            return jsonify({"msg": "ignored"}), 200

        event = {
            "request_id": str(pr["id"]),
            "author": pr["user"]["login"],
            "action": action_type,
            "from_branch": pr["head"]["ref"],
            "to_branch": pr["base"]["ref"],
            "timestamp": datetime.utcnow().isoformat()
        }
        collection.insert_one(event)

    return jsonify({"status": "ok"}), 200


@app.route("/events")
def get_events():
    events = list(collection.find({}, {"_id": 0}).sort("timestamp", -1).limit(20))
    return jsonify(events)


@app.route("/")
def home():
    return render_template("index.html")


if __name__ == "__main__":
    app.run(port=5000, debug=True)
