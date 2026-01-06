
# from flask import Flask, request, Response, jsonify
# from ytmusicapi import YTMusic
# from yt_dlp import YoutubeDL
# import os
# import uuid
# import time
# import threading

# # ================= CONFIG =================

# LAST_REQUEST = 0
# DOWNLOAD_DIR = "downloads"
# os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# app = Flask(__name__)
# ytmusic = YTMusic()

# # ================= SEARCH =================

# def prepare_cookies():
#     cookies_path = "/tmp/cookies.txt"

#     cookies_data = os.environ.get("YTDLP_COOKIES")
#     if cookies_data:
#         with open(cookies_path, "w") as f:
#             f.write(cookies_data)
#         return cookies_path

#     return None

# def search_song(query):
#     results = ytmusic.search(query, filter="songs", limit=1)
#     if not results:
#         return None

#     song = results[0]

#     # Reject long tracks (>10 min)
#     if song.get("duration_seconds", 0) > 600:
#         return None

#     return {
#         "videoId": song["videoId"],
#         "title": song["title"],
#         "artist": song["artists"][0]["name"]
#     }

# # ================= CLEANUP =================

# def delete_file_later(path, delay=120):
#     """Delete file after delay - increased to 2 minutes for safety"""
#     def _delete():
#         time.sleep(delay)
#         try:
#             if os.path.exists(path):
#                 os.remove(path)
#                 print(f"Cleaned up: {path}")
#         except Exception as e:
#             print(f"Failed to delete {path}: {e}")
#     threading.Thread(target=_delete, daemon=True).start()

# # ================= DOWNLOAD =================

# def download_mp3(video_id):
#     unique_id = uuid.uuid4().hex
    
#     # Use explicit output template
#     output_template = os.path.join(
#         DOWNLOAD_DIR,
#         f"song_{unique_id}.%(ext)s"
#     )

#     cookies_path = prepare_cookies()

#     ydl_opts = {
#     "format": "bestaudio/best",
#     "outtmpl": output_template,
#     "postprocessors": [{
#         "key": "FFmpegExtractAudio",
#         "preferredcodec": "mp3",
#         "preferredquality": "192",
#     }],
#     "quiet": False,
#     "no_warnings": False,
#     }   

#     if cookies_path:
#         ydl_opts["cookies"] = cookies_path

#     try:
#         with YoutubeDL(ydl_opts) as ydl:
#             info = ydl.extract_info(
#                 f"https://music.youtube.com/watch?v={video_id}",
#                 download=True
#             )
            
#             # Get the actual output path
#             if "requested_downloads" in info and len(info["requested_downloads"]) > 0:
#                 final_path = info["requested_downloads"][0]["filepath"]
#             else:
#                 # Fallback: construct expected path
#                 final_path = os.path.join(DOWNLOAD_DIR, f"song_{unique_id}.mp3")

#         # Wait for file to be fully written and closed
#         max_wait = 60  # 30 seconds max
#         for attempt in range(max_wait):
#             if os.path.exists(final_path):
#                 # Check if file size is stable (not still being written)
#                 size1 = os.path.getsize(final_path)
#                 time.sleep(0.5)
#                 size2 = os.path.getsize(final_path)
                
#                 if size1 == size2 and size1 > 0:
#                     print(f"File ready: {final_path} ({size1} bytes)")
#                     return final_path
#             time.sleep(0.5)

#         raise FileNotFoundError(f"MP3 file not created: {final_path}")
        
#     except Exception as e:
#         print(f"Download error: {e}")
#         raise

# # ================= STREAMING =================

# def generate_file_stream(file_path, chunk_size=8192):
#     """
#     Stream file in chunks to avoid loading entire file into memory
#     and ensure clean binary transfer
#     """
#     with open(file_path, 'rb') as f:
#         while True:
#             chunk = f.read(chunk_size)
#             if not chunk:
#                 break
#             yield chunk

# # ================= API =================

# @app.route("/search", methods=["POST"])
# def search():
#     """Metadata-only endpoint"""
#     try:
#         data = request.get_json()
#         if not data or "query" not in data:
#             return jsonify({"error": "Missing query"}), 400

#         query = data["query"]
#         song = search_song(query)
        
#         if not song:
#             return jsonify({"error": "Song not found"}), 404

#         return jsonify({
#             "title": song["title"],
#             "artist": song["artist"],
#             "videoId": song["videoId"]
#         })
#     except Exception as e:
#         print(f"Search error: {e}")
#         return jsonify({"error": "Search failed"}), 500


# @app.route("/download", methods=["POST"])
# def download():
#     global LAST_REQUEST

#     try:
#         # ---- Rate limit ----
#         if time.time() - LAST_REQUEST < 5:
#             return jsonify({"error": "Too many requests"}), 429
#         LAST_REQUEST = time.time()

#         # ---- Validate input ----
#         data = request.get_json()
#         if not data or "query" not in data:
#             return jsonify({"error": "Missing query"}), 400

#         query = data["query"]
#         print(f"Download request: {query}")

#         # ---- Search ----
#         song = search_song(query)
#         if not song:
#             return jsonify({"error": "Song not found"}), 404

#         print(f"Found: {song['title']} by {song['artist']}")

#         # ---- Download ----
#         file_path = download_mp3(song["videoId"])

#         if not os.path.exists(file_path):
#             return jsonify({"error": "File not created"}), 500

#         # Get file size for Content-Length
#         file_size = os.path.getsize(file_path)
#         print(f"Streaming file: {file_path} ({file_size} bytes)")

#         # ---- Use send_file with proper configuration ----
#         # send_file is more reliable than manual streaming
#         from flask import send_file as flask_send_file
        
#         response = flask_send_file(
#             file_path,
#             mimetype="audio/mpeg",
#             as_attachment=False,
#             download_name=f"{song['title']} - {song['artist']}.mp3"
#         )
        
#         # Custom metadata headers
#         response.headers["X-Title"] = song["title"]
#         response.headers["X-Artist"] = song["artist"]

#         # Schedule cleanup after response is sent
#         delete_file_later(file_path, delay=120)
        
#         return response

#     except FileNotFoundError as e:
#         print(f"File error: {e}")
#         return jsonify({"error": "Download failed"}), 500
#     except Exception as e:
#         print(f"Download error: {e}")
#         return jsonify({"error": "Internal server error"}), 500

# # ================= RUN =================

# if __name__ == "__main__":
#     print("Starting Flask server on http://0.0.0.0:5000")
#     print(f"Download directory: {os.path.abspath(DOWNLOAD_DIR)}")
#     app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)

# from flask import Flask, request, jsonify, send_file
# from ytmusicapi import YTMusic
# from yt_dlp import YoutubeDL
# import os
# import uuid
# import time
# import threading
# import traceback

# # ================= CONFIG =================

# LAST_REQUEST = 0
# DOWNLOAD_DIR = "downloads"
# os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# app = Flask(__name__)
# ytmusic = YTMusic()

# # ================= HELPERS =================

# def prepare_cookies():
#     """
#     Reads cookies from Render Secret File (YTDLP_COOKIES)
#     and writes them to a temp file for yt-dlp.
#     """
#     cookies_data = os.environ.get("YTDLP_COOKIES")
#     if not cookies_data:
#         return None

#     cookies_path = "/tmp/cookies.txt"
#     with open(cookies_path, "w", encoding="utf-8") as f:
#         f.write(cookies_data)
#     return cookies_path


# def get_ffmpeg_location():
#     """
#     Windows: ffmpeg must be in PATH (return None)
#     Linux (Render): ffmpeg is at /usr/bin/ffmpeg
#     """
#     if os.name == "nt":  # Windows
#         return None
#     return "/usr/bin/ffmpeg"


# def delete_file_later(path, delay=120):
#     def _delete():
#         time.sleep(delay)
#         try:
#             if os.path.exists(path):
#                 os.remove(path)
#                 print(f"Cleaned up: {path}")
#         except Exception as e:
#             print(f"Cleanup error: {e}")

#     threading.Thread(target=_delete, daemon=True).start()

# # ================= SEARCH =================

# def search_song(query):
#     results = ytmusic.search(query, filter="songs", limit=1)
#     if not results:
#         return None

#     song = results[0]

#     # Reject long tracks (>10 min)
#     if song.get("duration_seconds", 0) > 600:
#         return None

#     return {
#         "videoId": song["videoId"],
#         "title": song["title"],
#         "artist": song["artists"][0]["name"]
#     }

# # ================= DOWNLOAD =================

# def download_mp3(video_id):
#     unique_id = uuid.uuid4().hex
#     output_template = os.path.join(DOWNLOAD_DIR, f"song_{unique_id}.%(ext)s")

#     cookies_path = prepare_cookies()
#     ffmpeg_location = get_ffmpeg_location()

#     ydl_opts = {
#         "format": "bestaudio/best",
#         "outtmpl": output_template,
#         "postprocessors": [{
#             "key": "FFmpegExtractAudio",
#             "preferredcodec": "mp3",
#             "preferredquality": "192",
#         }],
#         "quiet": False,
#         "no_warnings": False,
#     }

#     if cookies_path:
#         ydl_opts["cookies"] = cookies_path

#     if ffmpeg_location:
#         ydl_opts["ffmpeg_location"] = ffmpeg_location

#     try:
#         with YoutubeDL(ydl_opts) as ydl:
#             info = ydl.extract_info(
#                 f"https://www.youtube.com/watch?v={video_id}",
#                 download=True
#             )

#             # Determine final file path
#             if "requested_downloads" in info and info["requested_downloads"]:
#                 final_path = info["requested_downloads"][0]["filepath"]
#             else:
#                 final_path = os.path.join(DOWNLOAD_DIR, f"song_{unique_id}.mp3")

#         # Wait until file is fully written
#         for _ in range(60):
#             if os.path.exists(final_path) and os.path.getsize(final_path) > 0:
#                 return final_path
#             time.sleep(0.5)

#         raise FileNotFoundError("MP3 file was not created")

#     except Exception:
#         print("DOWNLOAD FAILED")
#         traceback.print_exc()
#         raise

# # ================= API =================

# @app.route("/search", methods=["POST"])
# def search():
#     data = request.get_json(force=True, silent=True)
#     if not data or "query" not in data:
#         return jsonify({"error": "Missing query"}), 400

#     song = search_song(data["query"])
#     if not song:
#         return jsonify({"error": "Song not found"}), 404

#     return jsonify(song)


# @app.route("/download", methods=["POST"])
# def download():
#     global LAST_REQUEST

#     # Rate limit
#     if time.time() - LAST_REQUEST < 5:
#         return jsonify({"error": "Too many requests"}), 429
#     LAST_REQUEST = time.time()

#     data = request.get_json(force=True, silent=True)
#     if not data or "query" not in data:
#         return jsonify({"error": "Missing query"}), 400

#     song = search_song(data["query"])
#     if not song:
#         return jsonify({"error": "Song not found"}), 404

#     file_path = download_mp3(song["videoId"])

#     response = send_file(
#         file_path,
#         mimetype="audio/mpeg",
#         as_attachment=True,
#         download_name=f"{song['title']} - {song['artist']}.mp3"
#     )

#     response.headers["X-Title"] = song["title"]
#     response.headers["X-Artist"] = song["artist"]

#     delete_file_later(file_path, delay=120)
#     return response

# # ================= RUN =================

# if __name__ == "__main__":
#     print("Starting Flask server on http://0.0.0.0:5000")
#     app.run(host="0.0.0.0", port=5000, threaded=True)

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

# ================= RUN =================

if __name__ == "__main__":
    print("Starting Flask server on http://0.0.0.0:5000")
    app.run(host="0.0.0.0", port=5000, threaded=True)
