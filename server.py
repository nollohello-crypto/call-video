"""
Minimal WebRTC signaling server.

This server does NOT carry video/audio. It only relays the small
JSON messages (offer / answer / ICE candidates) that two browsers
need to exchange before they can connect to each other directly
(peer-to-peer). Once connected, video/audio flows browser-to-browser.

Run:
    pip install flask flask-socketio
    python server.py
Then open http://localhost:5000 in TWO browser tabs (or two devices
on the same network, using your machine's LAN IP instead of localhost).
"""

from flask import Flask, render_template
from flask_socketio import SocketIO, emit, join_room

app = Flask(__name__)
app.config["SECRET_KEY"] = "dev-secret"
socketio = SocketIO(app, cors_allowed_origins="*")

# room_name -> set of socket ids currently in that room
rooms = {}


@app.route("/")
def index():
    return render_template("index.html")


@socketio.on("connect")
def on_connect():
    print(f"[connect] {request_sid()}")


@socketio.on("disconnect")
def on_disconnect():
    sid = request_sid()
    for room, members in list(rooms.items()):
        if sid in members:
            members.discard(sid)
            emit("peer-left", {"sid": sid}, room=room)
            if not members:
                del rooms[room]
    print(f"[disconnect] {sid}")


@socketio.on("join")
def on_join(data):
    """A browser wants to join a room (room = the 'call ID' both sides type in)."""
    room = data["room"]
    sid = request_sid()

    join_room(room)
    existing = rooms.setdefault(room, set())

    # Tell the new peer who is already in the room (0 or 1 other sid, since
    # this demo supports 2 people per room).
    emit("joined", {"room": room, "peers": list(existing)})

    # Tell existing peer(s) that a new person arrived, so they can initiate
    # the WebRTC offer.
    emit("peer-joined", {"sid": sid}, room=room, include_self=False)

    existing.add(sid)


@socketio.on("signal")
def on_signal(data):
    """Relay an offer/answer/ICE-candidate to a specific peer by sid."""
    target = data["target"]
    emit(
        "signal",
        {"sender": request_sid(), "payload": data["payload"]},
        room=target,
    )


def request_sid():
    from flask import request

    return request.sid


if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=5000, debug=True, allow_unsafe_werkzeug=True)