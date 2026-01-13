
from flask import Flask, request, jsonify, send_file
from ytmusicapi import YTMusic
from yt_dlp import YoutubeDL
import os
import uuid
import time
import threading

# ================= CONFIG =================

LAST_REQUEST = 0
DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

app = Flask(__name__)
ytmusic = YTMusic()

# ================= CLEANUP =================

def delete_file_later(path, delay=120):
    def _delete():
        time.sleep(delay)
        try:
            if os.path.exists(path):
                os.remove(path)
                print(f"Cleaned up: {path}")
        except Exception as e:
            print(f"Cleanup error: {e}")

    threading.Thread(target=_delete, daemon=True).start()

# ================= SEARCH =================

def search_song(query):
    results = ytmusic.search(query, filter="songs", limit=1)
    if not results:
        return None

    song = results[0]

    if song.get("duration_seconds", 0) > 600:
        return None

    return {
        "videoId": song["videoId"],
        "title": song["title"],
        "artist": song["artists"][0]["name"]
    }

# ================= DOWNLOAD (WEBM ONLY) =================

def download_webm(video_id):
    unique_id = uuid.uuid4().hex
    output_path = os.path.join(DOWNLOAD_DIR, f"song_{unique_id}.webm")

    ydl_opts = {
        "format": "bestaudio[ext=webm]/bestaudio",
        "outtmpl": output_path,
        "quiet": False,
        "no_warnings": False,
    }

    with YoutubeDL(ydl_opts) as ydl:
        ydl.download([f"https://www.youtube.com/watch?v={video_id}"])

    for _ in range(60):
        if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
            return output_path
        time.sleep(0.5)

    raise FileNotFoundError("WEBM file not created")

def convert_webm_to_ogg(webm_path):
    ogg_path = webm_path.replace(".webm", ".ogg")

    cmd = (
        f'ffmpeg -y -i "{webm_path}" '
        f'-c:a libopus -b:a 48k "{ogg_path}"'
    )

    os.system(cmd)

    if not os.path.exists(ogg_path) or os.path.getsize(ogg_path) == 0:
        raise RuntimeError("OGG conversion failed")

    return ogg_path

def convert_webm_to_mp3(webm_path):
    mp3_path = webm_path.replace(".webm", ".mp3")

    cmd = (
        f'ffmpeg -y -i "{webm_path}" '
        f'-vn -ab 128k "{mp3_path}"'
    )

    os.system(cmd)

    if not os.path.exists(mp3_path) or os.path.getsize(mp3_path) == 0:
        raise RuntimeError("MP3 conversion failed")

    return mp3_path

def convert_webm_to_m4a(webm_path):
    m4a_path = webm_path.replace(".webm", ".m4a")

    cmd = (
        f'ffmpeg -y -i "{webm_path}" '
        f'-c:a aac -b:a 128k "{m4a_path}"'
    )

    os.system(cmd)

    if not os.path.exists(m4a_path) or os.path.getsize(m4a_path) == 0:
        raise RuntimeError("M4A conversion failed")

    return m4a_path



# ================= API =================

@app.route("/search", methods=["POST"])
def search():
    data = request.get_json(force=True, silent=True)
    if not data or "query" not in data:
        return jsonify({"error": "Missing query"}), 400

    song = search_song(data["query"])
    if not song:
        return jsonify({"error": "Song not found"}), 404

    return jsonify(song)


@app.route("/download", methods=["POST"])
def download():
    global LAST_REQUEST

    if time.time() - LAST_REQUEST < 5:
        return jsonify({"error": "Too many requests"}), 429
    LAST_REQUEST = time.time()

    data = request.get_json(force=True, silent=True)
    if not data or "query" not in data:
        return jsonify({"error": "Missing query"}), 400

    song = search_song(data["query"])
    if not song:
        return jsonify({"error": "Song not found"}), 404

    file_path = download_webm(song["videoId"])

    response = send_file(
        file_path,
        mimetype="audio/webm",
        as_attachment=True,
        download_name=f"{song['title']} - {song['artist']}.webm"
    )

    response.headers["X-Title"] = song["title"]
    response.headers["X-Artist"] = song["artist"]

    delete_file_later(file_path, delay=120)
    return response


@app.route("/download/voice", methods=["POST"])
def download_voice():
    global LAST_REQUEST

    if time.time() - LAST_REQUEST < 5:
        return jsonify({"error": "Too many requests"}), 429
    LAST_REQUEST = time.time()

    data = request.get_json(force=True, silent=True)
    if not data or "query" not in data:
        return jsonify({"error": "Missing query"}), 400

    song = search_song(data["query"])
    if not song:
        return jsonify({"error": "Song not found"}), 404

    # 1. Download WEBM
    webm_path = download_webm(song["videoId"])

    # 2. Convert to OGG (Opus)
    ogg_path = convert_webm_to_ogg(webm_path)

    response = send_file(
        ogg_path,
        mimetype="audio/ogg; codecs=opus",
        as_attachment=False,
        download_name=f"{song['title']} - {song['artist']}.ogg"
    )

    response.headers["X-Title"] = song["title"]
    response.headers["X-Artist"] = song["artist"]

    # Cleanup both files
    delete_file_later(webm_path, delay=120)
    delete_file_later(ogg_path, delay=120)

    return response
@app.route("/download/mp3", methods=["POST"])


def download_mp3():
    global LAST_REQUEST

    if time.time() - LAST_REQUEST < 5:
        return jsonify({"error": "Too many requests"}), 429
    LAST_REQUEST = time.time()

    data = request.get_json(force=True, silent=True)
    if not data or "query" not in data:
        return jsonify({"error": "Missing query"}), 400

    song = search_song(data["query"])
    if not song:
        return jsonify({"error": "Song not found"}), 404

    webm_path = download_webm(song["videoId"])
    mp3_path = convert_webm_to_mp3(webm_path)

    response = send_file(
        mp3_path,
        mimetype="audio/mpeg",
        as_attachment=True,
        download_name=f"{song['title']} - {song['artist']}.mp3"
    )

    delete_file_later(webm_path, delay=120)
    delete_file_later(mp3_path, delay=120)

    return response

@app.route("/download/m4a", methods=["POST"])
def download_m4a():
    global LAST_REQUEST

    if time.time() - LAST_REQUEST < 5:
        return jsonify({"error": "Too many requests"}), 429
    LAST_REQUEST = time.time()

    data = request.get_json(force=True, silent=True)
    if not data or "query" not in data:
        return jsonify({"error": "Missing query"}), 400

    song = search_song(data["query"])
    if not song:
        return jsonify({"error": "Song not found"}), 404

    webm_path = download_webm(song["videoId"])
    m4a_path = convert_webm_to_m4a(webm_path)

    response = send_file(
        m4a_path,
        mimetype="audio/mp4",
        as_attachment=False,
        download_name=f"{song['title']} - {song['artist']}.m4a"
    )

    delete_file_later(webm_path, delay=120)
    delete_file_later(m4a_path, delay=120)

    return response

# ================= RUN =================

if __name__ == "__main__":
    print("Starting Flask server on http://0.0.0.0:5000")
    app.run(host="0.0.0.0", port=5000, threaded=True)
