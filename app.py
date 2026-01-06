# # # from flask import Flask, request, send_file, jsonify
# # # from ytmusicapi import YTMusic
# # # from yt_dlp import YoutubeDL
# # # import os
# # # import uuid
# # # import time
# # # import threading
# # # LAST_REQUEST = 0

# # # app = Flask(__name__)
# # # ytmusic = YTMusic()

# # # DOWNLOAD_DIR = "downloads"
# # # os.makedirs(DOWNLOAD_DIR, exist_ok=True)


# # # def search_song(query):
# # #     results = ytmusic.search(query, filter="songs", limit=1)
# # #     if not results:
# # #         return None
# # #     song = results[0]
# # #     if song.get("duration_seconds", 0) > 600:
# # #         return None
# # #     return {
# # #         "videoId": song["videoId"],
# # #         "title": song["title"],
# # #         "artist": song["artists"][0]["name"]
# # #     }
# # # def delete_file_later(path, delay=60):
# # #     def _delete():
# # #         time.sleep(delay)
# # #         if os.path.exists(path):
# # #             os.remove(path)
# # #     threading.Thread(target=_delete, daemon=True).start()

# # # def download_mp3(video_id, title, artist):
# # #     safe_name = f"{title} - {artist}".replace("/", "_")
# # #     unique_id = uuid.uuid4().hex

# # #     output_template = os.path.join(
# # #         DOWNLOAD_DIR,
# # #         f"{safe_name}_{unique_id}.%(ext)s"
# # #     )

# # #     ydl_opts = {
# # #         "format": "bestaudio/best",
# # #         "outtmpl": output_template,
# # #         "postprocessors": [{
# # #             "key": "FFmpegExtractAudio",
# # #             "preferredcodec": "mp3",
# # #             "preferredquality": "192",
# # #         }],
# # #         "quiet": True,
# # #     }

# # #     with YoutubeDL(ydl_opts) as ydl:
# # #         ydl.download([f"https://music.youtube.com/watch?v={video_id}"])

# # #     # ✅ Wait for the mp3 to actually exist (Windows-safe)
# # #     expected_mp3 = os.path.join(
# # #         DOWNLOAD_DIR,
# # #         f"{safe_name}_{unique_id}.mp3"
# # #     )

# # #     for _ in range(20):  # wait up to ~10 seconds
# # #         if os.path.exists(expected_mp3):
# # #             return expected_mp3, os.path.basename(expected_mp3)
# # #         time.sleep(0.5)

# # #     raise FileNotFoundError("MP3 file was not created in time")




# # # @app.route("/download", methods=["POST"])

# # # def download():
# # #     global LAST_REQUEST
# # #     if time.time() - LAST_REQUEST < 5:
# # #         return jsonify({"error": "Too many requests"}), 429
# # #     LAST_REQUEST = time.time()

# # #     data = request.get_json()
# # #     if not data or "query" not in data:
# # #         return jsonify({"error": "Missing query"}), 400

# # #     query = data["query"]

# # #     song = search_song(query)
# # #     if not song:
# # #         return jsonify({"error": "Song not found"}), 404
    
# # #     file_path, download_name = download_mp3(
# # #         song["videoId"], song["title"], song["artist"]
# # #     )

# # #     response = send_file(
# # #     file_path,
# # #     as_attachment=True,
# # #     download_name=download_name
# # #     )

# # #     delete_file_later(file_path)
# # #     return response

# # # if __name__ == "__main__":
# # #     app.run(host="0.0.0.0", port=5000, debug=False)

# # from flask import Flask, request, send_file, jsonify
# # from ytmusicapi import YTMusic
# # from yt_dlp import YoutubeDL
# # import os
# # import uuid
# # import time
# # import threading

# # LAST_REQUEST = 0

# # app = Flask(__name__)
# # ytmusic = YTMusic()

# # DOWNLOAD_DIR = "downloads"
# # os.makedirs(DOWNLOAD_DIR, exist_ok=True)


# # # ---------------- SEARCH ----------------

# # def search_song(query):
# #     results = ytmusic.search(query, filter="songs", limit=1)
# #     if not results:
# #         return None

# #     song = results[0]

# #     if song.get("duration_seconds", 0) > 600:
# #         return None

# #     return {
# #         "videoId": song["videoId"],
# #         "title": song["title"],
# #         "artist": song["artists"][0]["name"]
# #     }


# # # ---------------- CLEANUP ----------------

# # def delete_file_later(path, delay=60):
# #     def _delete():
# #         time.sleep(delay)
# #         if os.path.exists(path):
# #             os.remove(path)
# #     threading.Thread(target=_delete, daemon=True).start()


# # # ---------------- DOWNLOAD ----------------
# # # ✅ THIS FUNCTION IS THE FIX

# # def download_mp3(video_id):
# #     unique_id = uuid.uuid4().hex

# #     ydl_opts = {
# #         "format": "bestaudio/best",
# #         "outtmpl": os.path.join(
# #             DOWNLOAD_DIR,
# #             f"%(title)s_{unique_id}.%(ext)s"
# #         ),
# #         "postprocessors": [{
# #             "key": "FFmpegExtractAudio",
# #             "preferredcodec": "mp3",
# #             "preferredquality": "192",
# #         }],
# #         "quiet": True,
# #     }

# #     with YoutubeDL(ydl_opts) as ydl:
# #         info = ydl.extract_info(
# #             f"https://music.youtube.com/watch?v={video_id}",
# #             download=True
# #         )

# #         # ✅ THIS is the real final MP3 file path
# #         final_mp3 = info["requested_downloads"][0]["filepath"]

# #     # ⏳ Windows FS safety wait
# #     for _ in range(40):  # ~20 seconds max
# #         if os.path.exists(final_mp3):
# #             return final_mp3, os.path.basename(final_mp3)
# #         time.sleep(0.5)

# #     raise FileNotFoundError("yt-dlp did not produce MP3")


# # # ---------------- API ----------------

# # @app.route("/download", methods=["POST"])
# # def download():
# #     global LAST_REQUEST

# #     if time.time() - LAST_REQUEST < 5:
# #         return jsonify({"error": "Too many requests"}), 429
# #     LAST_REQUEST = time.time()

# #     data = request.get_json()
# #     if not data or "query" not in data:
# #         return jsonify({"error": "Missing query"}), 400

# #     query = data["query"]

# #     song = search_song(query)
# #     if not song:
# #         return jsonify({"error": "Song not found"}), 404

# #     file_path, download_name = download_mp3(song["videoId"])

# #     response = send_file(
# #         file_path,
# #         as_attachment=True,
# #         download_name=download_name,
# #         mimetype="audio/mpeg"
# #     )

# #     delete_file_later(file_path)
# #     return response


# # # ---------------- RUN ----------------

# # if __name__ == "__main__":
# #     app.run(host="0.0.0.0", port=5000, debug=False)


# from flask import Flask, request, send_file, jsonify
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

# def delete_file_later(path, delay=60):
#     def _delete():
#         time.sleep(delay)
#         if os.path.exists(path):
#             os.remove(path)
#     threading.Thread(target=_delete, daemon=True).start()

# # ================= DOWNLOAD =================
# # ✅ yt-dlp SAFE, AUTHORITATIVE OUTPUT

# def download_mp3(video_id):
#     unique_id = uuid.uuid4().hex

#     ydl_opts = {
#         "format": "bestaudio/best",
#         "outtmpl": os.path.join(
#             DOWNLOAD_DIR,
#             f"%(title)s_{unique_id}.%(ext)s"
#         ),
#         "postprocessors": [{
#             "key": "FFmpegExtractAudio",
#             "preferredcodec": "mp3",
#             "preferredquality": "192",
#         }],
#         "quiet": True,
#     }

#     with YoutubeDL(ydl_opts) as ydl:
#         info = ydl.extract_info(
#             f"https://music.youtube.com/watch?v={video_id}",
#             download=True
#         )

#         # ✅ Final, real MP3 path (post-FFmpeg)
#         final_mp3 = info["requested_downloads"][0]["filepath"]

#     # Windows FS safety wait
#     for _ in range(40):  # ~20 seconds
#         if os.path.exists(final_mp3):
#             return final_mp3, os.path.basename(final_mp3)
#         time.sleep(0.5)

#     raise FileNotFoundError("MP3 was not created")

# # ================= API =================

# @app.route("/search", methods=["POST"])
# def search():
#     """
#     Metadata-only endpoint.
#     No download happens here.
#     """
#     data = request.get_json()
#     if not data or "query" not in data:
#         return jsonify({"error": "Missing query"}), 400

#     query = data["query"]

#     song = search_song(query)
#     if not song:
#         return jsonify({"error": "Song not found"}), 404

#     return jsonify({
#         "title": song["title"],
#         "artist": song["artist"],
#         "videoId": song["videoId"]
#     })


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

#         # ---- Search ----
#         song = search_song(query)
#         if not song:
#             return jsonify({"error": "Song not found"}), 404

#         # ---- Download ----
#         file_path, download_name = download_mp3(song["videoId"])

#         if not os.path.exists(file_path):
#             return jsonify({"error": "File not ready"}), 500

#         # ---- Stream ----
#         response = send_file(
#             file_path,
#             as_attachment=True,
#             download_name=download_name,
#             mimetype="audio/mpeg"
#         )

#         # ---- Metadata headers for Android ----
#         response.headers["X-Title"] = song["title"]
#         response.headers["X-Artist"] = song["artist"]

#         delete_file_later(file_path)
#         return response

#     except Exception as e:
#         print("DOWNLOAD ERROR:", e)
#         return jsonify({"error": "Internal server error"}), 500

# # ================= RUN =================

# if __name__ == "__main__":
#     app.run(host="0.0.0.0", port=5000, debug=False)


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

#     ydl_opts = {
#         "format": "bestaudio/best",
#         "outtmpl": output_template,
#         "postprocessors": [{
#             "key": "FFmpegExtractAudio",
#             "preferredcodec": "mp3",
#             "preferredquality": "192",
#         }],
#         "quiet": True,
#         "no_warnings": True,
#     }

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

#         # ---- Stream with proper headers ----
#         response = Response(
#             generate_file_stream(file_path),
#             mimetype="audio/mpeg",
#             direct_passthrough=True
#         )
        
#         # Set proper headers
#         response.headers["Content-Length"] = str(file_size)
#         response.headers["Content-Type"] = "audio/mpeg"
#         response.headers["Accept-Ranges"] = "bytes"
#         response.headers["Cache-Control"] = "no-cache"
        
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


from flask import Flask, request, Response, jsonify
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

# ================= SEARCH =================

def search_song(query):
    results = ytmusic.search(query, filter="songs", limit=1)
    if not results:
        return None

    song = results[0]

    # Reject long tracks (>10 min)
    if song.get("duration_seconds", 0) > 600:
        return None

    return {
        "videoId": song["videoId"],
        "title": song["title"],
        "artist": song["artists"][0]["name"]
    }

# ================= CLEANUP =================

def delete_file_later(path, delay=120):
    """Delete file after delay - increased to 2 minutes for safety"""
    def _delete():
        time.sleep(delay)
        try:
            if os.path.exists(path):
                os.remove(path)
                print(f"Cleaned up: {path}")
        except Exception as e:
            print(f"Failed to delete {path}: {e}")
    threading.Thread(target=_delete, daemon=True).start()

# ================= DOWNLOAD =================

def download_mp3(video_id):
    unique_id = uuid.uuid4().hex
    
    # Use explicit output template
    output_template = os.path.join(
        DOWNLOAD_DIR,
        f"song_{unique_id}.%(ext)s"
    )

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": output_template,
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }],
        "quiet": True,
        "no_warnings": True,
    }

    try:
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(
                f"https://music.youtube.com/watch?v={video_id}",
                download=True
            )
            
            # Get the actual output path
            if "requested_downloads" in info and len(info["requested_downloads"]) > 0:
                final_path = info["requested_downloads"][0]["filepath"]
            else:
                # Fallback: construct expected path
                final_path = os.path.join(DOWNLOAD_DIR, f"song_{unique_id}.mp3")

        # Wait for file to be fully written and closed
        max_wait = 60  # 30 seconds max
        for attempt in range(max_wait):
            if os.path.exists(final_path):
                # Check if file size is stable (not still being written)
                size1 = os.path.getsize(final_path)
                time.sleep(0.5)
                size2 = os.path.getsize(final_path)
                
                if size1 == size2 and size1 > 0:
                    print(f"File ready: {final_path} ({size1} bytes)")
                    return final_path
            time.sleep(0.5)

        raise FileNotFoundError(f"MP3 file not created: {final_path}")
        
    except Exception as e:
        print(f"Download error: {e}")
        raise

# ================= STREAMING =================

def generate_file_stream(file_path, chunk_size=8192):
    """
    Stream file in chunks to avoid loading entire file into memory
    and ensure clean binary transfer
    """
    with open(file_path, 'rb') as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            yield chunk

# ================= API =================

@app.route("/search", methods=["POST"])
def search():
    """Metadata-only endpoint"""
    try:
        data = request.get_json()
        if not data or "query" not in data:
            return jsonify({"error": "Missing query"}), 400

        query = data["query"]
        song = search_song(query)
        
        if not song:
            return jsonify({"error": "Song not found"}), 404

        return jsonify({
            "title": song["title"],
            "artist": song["artist"],
            "videoId": song["videoId"]
        })
    except Exception as e:
        print(f"Search error: {e}")
        return jsonify({"error": "Search failed"}), 500


@app.route("/download", methods=["POST"])
def download():
    global LAST_REQUEST

    try:
        # ---- Rate limit ----
        if time.time() - LAST_REQUEST < 5:
            return jsonify({"error": "Too many requests"}), 429
        LAST_REQUEST = time.time()

        # ---- Validate input ----
        data = request.get_json()
        if not data or "query" not in data:
            return jsonify({"error": "Missing query"}), 400

        query = data["query"]
        print(f"Download request: {query}")

        # ---- Search ----
        song = search_song(query)
        if not song:
            return jsonify({"error": "Song not found"}), 404

        print(f"Found: {song['title']} by {song['artist']}")

        # ---- Download ----
        file_path = download_mp3(song["videoId"])

        if not os.path.exists(file_path):
            return jsonify({"error": "File not created"}), 500

        # Get file size for Content-Length
        file_size = os.path.getsize(file_path)
        print(f"Streaming file: {file_path} ({file_size} bytes)")

        # ---- Use send_file with proper configuration ----
        # send_file is more reliable than manual streaming
        from flask import send_file as flask_send_file
        
        response = flask_send_file(
            file_path,
            mimetype="audio/mpeg",
            as_attachment=False,
            download_name=f"{song['title']} - {song['artist']}.mp3"
        )
        
        # Custom metadata headers
        response.headers["X-Title"] = song["title"]
        response.headers["X-Artist"] = song["artist"]

        # Schedule cleanup after response is sent
        delete_file_later(file_path, delay=120)
        
        return response

    except FileNotFoundError as e:
        print(f"File error: {e}")
        return jsonify({"error": "Download failed"}), 500
    except Exception as e:
        print(f"Download error: {e}")
        return jsonify({"error": "Internal server error"}), 500

# ================= RUN =================

if __name__ == "__main__":
    print("Starting Flask server on http://0.0.0.0:5000")
    print(f"Download directory: {os.path.abspath(DOWNLOAD_DIR)}")
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)