import os
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
import httpx
import asyncpg

from fastapi.middleware.cors import CORSMiddleware

# --- GEMINI AI EXPLANATION UTILITY ---
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent"

async def get_ai_explanation(item):
    # Compose a prompt for Gemini
    prompt = (
        f"In 1-2 friendly sentences, explain why this {item['item_type']} is recommended for a user who likes these genres and languages. "
        f"Title: {item['title']}. Description: {item.get('description', '')}"
    )
    payload = {
        "contents": [{
            "role": "user",
            "parts": [{"text": prompt}]
        }]
    }
    if not GEMINI_API_KEY:
        return "Recommended for you based on your interests."
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{GEMINI_API_URL}?key={GEMINI_API_KEY}",
                json=payload,
                timeout=20,
            )
            resp.raise_for_status()
            result = resp.json()
        return result["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        print(f"[Gemini] Error: {e}")
        return "Recommended for you based on your interests."

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

TMDB_KEY = os.environ["TMDB_API_KEY"]
GBOOKS_KEY = os.environ["GOOGLE_BOOKS_API_KEY"]
DATABASE_URL = os.environ["DATABASE_URL"]
SPOTIFY_CLIENT_ID = os.environ["SPOTIFY_CLIENT_ID"]
SPOTIFY_CLIENT_SECRET = os.environ["SPOTIFY_CLIENT_SECRET"]

# --- GENRE & LANGUAGE MAPPING ---
TMDB_GENRE_NAME_TO_ID = {
    "action": "28",
    "romance": "10749",
    "comedy": "35",
    "drama": "18",
    "thriller": "53",
    "animation": "16",
    "adventure": "12",
    "crime": "80",
    "family": "10751",
    "fantasy": "14",
    "history": "36",
    "horror": "27",
    "mystery": "9648",
    "science fiction": "878",
    "sci-fi": "878",
    "music": "10402",
    "war": "10752",
    "western": "37"
}
LANGUAGE_NAME_TO_CODE = {
    "english": "en",
    "hindi": "hi",
    "telugu": "te",
    "tamil": "ta",
    "bengali": "bn",
    "marathi": "mr",
    "malayalam": "ml",
    "kannada": "kn",
    "punjabi": "pa",
    "gujarati": "gu",
    "urdu": "ur",
}

# Deezer genre mapping for English albums
DEEZER_GENRE_MAP = {
    "pop": "132", "rock": "152", "electro": "106", "jazz": "129", "classical": "98",
    "hip-hop": "116", "soundtrack": "465", "metal": "464", "indie": "85", "folk": "466",
    "dance": "113", "r&b": "144", "reggae": "197", "country": "16", "blues": "153"
}

# Supported Indian languages for Spotify
SPOTIFY_SUPPORTED_LANGUAGES = [
    "hindi", "telugu", "tamil", "punjabi", "bengali", "kannada", "malayalam", "marathi", "gujarati"
]

class OnboardingRequest(BaseModel):
    user_id: str
    email: str
    movie_genres: List[str]
    book_genres: List[str]
    album_genres: List[str]
    movie_languages: List[str]
    book_languages: List[str]
    album_languages: List[str]

async def get_pgpool():
    return await asyncpg.create_pool(DATABASE_URL)

def split_and_select_by_language(all_recs, total=40, min_per_lang=None):
    from collections import defaultdict
    lang_groups = defaultdict(list)
    for rec in all_recs:
        lang = rec.get("language", ["en"])
        lang_key = lang[0] if isinstance(lang, list) and lang else lang
        lang_groups[lang_key].append(rec)
    langs = list(lang_groups.keys())
    n_langs = len(langs)
    if n_langs == 0:
        return []
    per_lang = total // n_langs
    extra = total % n_langs
    selected = []
    for idx, lang in enumerate(langs):
        count = per_lang + (1 if idx < extra else 0)
        lang_groups[lang].sort(key=lambda x: x.get("rating") or 0, reverse=True)
        to_take = count
        if min_per_lang and len(lang_groups[lang]) < min_per_lang:
            to_take = len(lang_groups[lang])
        elif min_per_lang:
            to_take = max(count, min_per_lang)
        selected.extend(lang_groups[lang][:to_take])
    return selected

def dedup(items):
    seen = set()
    deduped = []
    for item in items:
        key = (item["item_id"], item["item_type"])
        if key not in seen:
            deduped.append(item)
            seen.add(key)
    return deduped

async def get_spotify_token():
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://accounts.spotify.com/api/token",
            data={"grant_type": "client_credentials"},
            auth=(SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET),
        )
        resp.raise_for_status()
        return resp.json()["access_token"]

async def get_albums_english_deezer(client, genres, limit):
    all_albums = []
    per_genre = max(1, limit // max(1, len(genres)))
    for genre in genres:
        genre_id = DEEZER_GENRE_MAP.get(genre.lower())
        if genre_id:
            deezer_url = f"https://api.deezer.com/chart/0/albums?genre_id={genre_id}&limit={per_genre}"
            resp = await client.get(deezer_url)
            for album in resp.json().get("data", []):
                all_albums.append({
                    "item_id": str(album["id"]),
                    "item_type": "album",
                    "title": album["title"],
                    "poster_url": album.get("cover_medium", ""),
                    "genre": [genre],
                    "language": ["english"],
                    "description": album.get("title", ""),
                    "detail_url": album["link"],
                    "provider_url": album["link"],
                })
    return all_albums[:limit]

async def get_albums_indian_spotify(client, token, genres, lang, limit):
    all_albums = []
    per_genre = max(1, limit // max(1, len(genres)))
    headers = {"Authorization": f"Bearer {token}"}
    for genre in genres:
        search_query = f"{lang.capitalize()} {genre.capitalize()}"
        resp = await client.get(
            "https://api.spotify.com/v1/search",
            params={"q": search_query, "type": "playlist", "limit": 1},
            headers=headers,
        )
        try:
            data = resp.json()
        except Exception as e:
            print(f"[Spotify] JSON decode error for {lang} {genre}: {e}")
            continue
        items = data.get("playlists", {}).get("items")
        if not isinstance(items, list) or len(items) == 0 or not isinstance(items[0], dict):
            print(f"[Spotify] No valid playlist for {lang} {genre} | Response: {items}")
            continue
        playlist_id = items[0]["id"]
        tracks_resp = await client.get(
            f"https://api.spotify.com/v1/playlists/{playlist_id}/tracks",
            headers=headers,
            params={"limit": per_genre}
        )
        try:
            tracks_data = tracks_resp.json()
        except Exception as e:
            print(f"[Spotify] Tracks JSON decode error for {lang} {genre}: {e}")
            continue
        for t in tracks_data.get("items", []):
            track = t.get("track")
            if track:
                all_albums.append({
                    "item_id": track["id"],
                    "item_type": "album",
                    "title": track["name"],
                    "poster_url": track["album"]["images"][0]["url"] if track["album"]["images"] else "",
                    "genre": [genre],
                    "language": [lang],
                    "description": ", ".join([a["name"] for a in track["artists"]]) if track.get("artists") else "",
                    "detail_url": track["external_urls"]["spotify"],
                    "provider_url": track["external_urls"]["spotify"],
                })
    return all_albums[:limit]

@app.post("/api/user/onboarding-complete")
async def onboarding_complete(data: OnboardingRequest):
    pool = await get_pgpool()
    TOTAL_RECS = 40
    user_album_languages = [l.lower() for l in data.album_languages]
    user_album_genres = [g.lower() for g in data.album_genres]

    # ------- ALBUMS DYNAMIC SPLIT: DEEZER (ENGLISH) + SPOTIFY (INDIAN) ---------
    lang_counts = {}
    lang_count = len([l for l in user_album_languages if l in ["english"] + SPOTIFY_SUPPORTED_LANGUAGES])
    if lang_count == 1:
        lang_counts = {user_album_languages[0]: TOTAL_RECS}
    elif lang_count == 2:
        if "english" in user_album_languages:
            lang_counts = {l: 20 for l in user_album_languages if l in ["english"] + SPOTIFY_SUPPORTED_LANGUAGES}
        else:
            for l in user_album_languages:
                lang_counts[l] = 20
    elif lang_count == 3:
        lang_counts = {}
        lang_counts["english"] = 20
        indian_langs = [l for l in user_album_languages if l != "english"]
        for l in indian_langs:
            lang_counts[l] = 10
    else:
        for l in user_album_languages:
            lang_counts[l] = TOTAL_RECS // lang_count

    all_albums = []
    async with httpx.AsyncClient() as client:
        # Deezer for English
        if "english" in lang_counts:
            albums_en = await get_albums_english_deezer(client, user_album_genres, lang_counts["english"])
            all_albums.extend(albums_en)
        # Spotify for Indian languages
        spotify_token = await get_spotify_token()
        for lang in user_album_languages:
            if lang in SPOTIFY_SUPPORTED_LANGUAGES and lang in lang_counts:
                albums_in = await get_albums_indian_spotify(client, spotify_token, user_album_genres, lang, lang_counts[lang])
                all_albums.extend(albums_in)

    all_albums = dedup(all_albums)
    all_albums = all_albums[:40]  # Ensure no more than 40

    # MOVIES + BOOKS: Your original logic (unchanged)
    user_movie_genres = [TMDB_GENRE_NAME_TO_ID.get(g.lower(), g) for g in data.movie_genres]
    user_movie_languages = [LANGUAGE_NAME_TO_CODE.get(l.lower(), l) for l in data.movie_languages]
    user_book_languages = [LANGUAGE_NAME_TO_CODE.get(l.lower(), l) for l in data.book_languages]
    user_book_genres = data.book_genres

    all_movies = []
    all_books = []
    async with httpx.AsyncClient() as client:
        # --- MOVIES (TMDb) ---
        for genre_id in user_movie_genres:
            for lang in user_movie_languages:
                url = (
                    f"https://api.themoviedb.org/3/discover/movie"
                    f"?api_key={TMDB_KEY}&with_genres={genre_id}&with_original_language={lang}&sort_by=vote_average.desc"
                )
                resp = await client.get(url)
                tmdb_data = resp.json().get("results", [])
                if not tmdb_data:
                    print(f"[TMDb] No movies for genre={genre_id} lang={lang}")
                for m in tmdb_data[:50]:
                    all_movies.append({
                        "item_id": str(m["id"]),
                        "item_type": "movie",
                        "title": m["title"],
                        "poster_url": f"https://image.tmdb.org/t/p/w500{m['poster_path']}" if m.get("poster_path") else None,
                        "genre": [str(g) for g in m.get("genre_ids", [])],
                        "language": [lang],
                        "rating": m.get("vote_average"),
                        "description": m.get("overview"),
                        "detail_url": f"https://www.themoviedb.org/movie/{m['id']}",
                        "provider_url": None,
                    })

        # --- BOOKS (Google Books) ---
        got_hindi = False
        hindi_books = []
        EN_LANG = "en"
        for genre in user_book_genres:
            for lang in user_book_languages:
                url = (
                    f"https://www.googleapis.com/books/v1/volumes?q=subject:{genre}&langRestrict={lang}&maxResults=40&key={GBOOKS_KEY}"
                )
                gb_resp = await client.get(url)
                gb_data = gb_resp.json().get("items", [])
                if not gb_data:
                    print(f"[Books] No books for genre={genre} lang={lang}")
                for b in gb_data:
                    info = b.get("volumeInfo", {})
                    book_lang = info.get("language", lang).lower()
                    book_obj = {
                        "item_id": b["id"],
                        "item_type": "book",
                        "title": info.get("title", ""),
                        "poster_url": info.get("imageLinks", {}).get("thumbnail", ""),
                        "genre": info.get("categories", []),
                        "language": [book_lang],
                        "rating": info.get("averageRating", 0),
                        "description": info.get("description", ""),
                        "detail_url": info.get("infoLink", ""),
                        "provider_url": info.get("previewLink", ""),
                    }
                    if book_lang == "hi":
                        got_hindi = True
                        hindi_books.append(book_obj)
                    all_books.append(book_obj)
                if "hi" in user_book_languages and len(hindi_books) < 5:
                    fallback_keywords = [
                        "Premchand", "Munshi Premchand", "Hindi Sahitya", "Kabir", "Harivansh Rai Bachchan", "Ramdhari Singh Dinkar"
                    ]
                    for kw in fallback_keywords:
                        url = (
                            f"https://www.googleapis.com/books/v1/volumes?q={kw}&langRestrict=hi&maxResults=10&key={GBOOKS_KEY}"
                        )
                        gb_resp = await client.get(url)
                        for b in gb_resp.json().get("items", []):
                            info = b.get("volumeInfo", {})
                            book_lang = info.get("language", "hi").lower()
                            if book_lang == "hi":
                                book_obj = {
                                    "item_id": b["id"],
                                    "item_type": "book",
                                    "title": info.get("title", ""),
                                    "poster_url": info.get("imageLinks", {}).get("thumbnail", ""),
                                    "genre": info.get("categories", []),
                                    "language": [book_lang],
                                    "rating": info.get("averageRating", 0),
                                    "description": info.get("description", ""),
                                    "detail_url": info.get("infoLink", ""),
                                    "provider_url": info.get("previewLink", ""),
                                }
                                if book_obj not in hindi_books:
                                    hindi_books.append(book_obj)
                        if len(hindi_books) >= 5:
                            break
        if "hi" in user_book_languages:
            all_books.extend(hindi_books[:10])

    all_movies = dedup(all_movies)[:40]
    all_books = dedup(all_books)[:40]

    # ---- SAVE ALL RECOMMENDATIONS TO DB (ai_explanation is NULL for now) ----
    async with pool.acquire() as conn:
        for item in all_movies + all_books + all_albums:
            await conn.execute("""
                INSERT INTO user_recommendations
                (user_id, item_id, item_type, title, poster_url, genre, language, rating, description, detail_url, provider_url, ai_explanation)
                VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,NULL)
                ON CONFLICT (user_id, item_id, item_type) DO NOTHING
            """,
            data.user_id, item["item_id"], item["item_type"], item["title"], item["poster_url"], item["genre"],
            item["language"], item.get("rating", None), item["description"], item["detail_url"], item["provider_url"])

        # ---- NOW UPDATE AI_EXPLANATION FOR ALL NEWLY SAVED ROWS ----
        rows = await conn.fetch("""
            SELECT id, item_id, item_type, title, description
            FROM user_recommendations
            WHERE user_id = $1 AND ai_explanation IS NULL
        """, data.user_id)
        for row in rows:
            try:
                # Compose item dict for prompt
                item = {
                    "item_type": row["item_type"],
                    "title": row["title"],
                    "description": row["description"] or ""
                }
                explanation = await get_ai_explanation(item)
            except Exception:
                explanation = "Recommended for you based on your interests."
            await conn.execute("""
                UPDATE user_recommendations
                SET ai_explanation = $1
                WHERE id = $2
            """, explanation, row["id"])

    return {
        "ok": True,
        "movies": len(all_movies),
        "books": len(all_books),
        "albums": len(all_albums)
    }

@app.get("/api/user/recommendations")
async def get_user_recommendations(user_id: str):
    pool = await get_pgpool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT item_id, item_type, title, poster_url, genre, language, rating, description, detail_url, provider_url, ai_explanation
            FROM user_recommendations
            WHERE user_id = $1
            ORDER BY item_type, created_at DESC
        """, user_id)
    recs = {"movies": [], "books": [], "albums": []}
    for row in rows:
        item = dict(row)
        if item["item_type"] == "movie":
            recs["movies"].append(item)
        elif item["item_type"] == "book":
            recs["books"].append(item)
        elif item["item_type"] == "album":
            recs["albums"].append(item)
    return recs

@app.get("/api/user/cross-recommend")
async def cross_recommend(
    user_id: str,
    item_id: str,
    item_type: str
):
    pool = await get_pgpool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT genre, language, title, description
            FROM user_recommendations
            WHERE user_id = $1 AND item_id = $2 AND item_type = $3
        """, user_id, item_id, item_type)
        if not row:
            return {"error": "Item not found for user."}

        genres = row["genre"] or []
        language = (row["language"] or ["en"])[0]
        title = row["title"]
        description = row["description"]

    async with httpx.AsyncClient() as client:
        related_books = []
        related_albums = []

        if item_type == "movie":
            for genre in genres:
                gb_url = f"https://www.googleapis.com/books/v1/volumes?q=subject:{genre}&langRestrict={language}&maxResults=3&key={GBOOKS_KEY}"
                gb_resp = await client.get(gb_url)
                for b in gb_resp.json().get("items", []):
                    info = b.get("volumeInfo", {})
                    related_books.append({
                        "item_id": b["id"],
                        "title": info.get("title", ""),
                        "poster_url": info.get("imageLinks", {}).get("thumbnail", ""),
                        "genre": info.get("categories", []),
                        "author": info.get("authors", []),
                        "description": info.get("description", ""),
                        "detail_url": info.get("infoLink", ""),
                        "provider_url": info.get("previewLink", ""),
                        "explanation": f"Recommended because it shares genre '{genre}' with '{title}'."
                    })
            for genre in genres:
                genre_resp = await client.get("https://api.deezer.com/genre")
                genre_data = [g for g in genre_resp.json().get("data", []) if g["name"].lower() == genre.lower()]
                if genre_data:
                    genre_id = genre_data[0]["id"]
                    albums_url = f"https://api.deezer.com/genre/{genre_id}/artists"
                    albums_resp = await client.get(albums_url)
                    for a in albums_resp.json().get("data", [])[:2]:
                        albums_list_resp = await client.get(f"https://api.deezer.com/artist/{a['id']}/albums")
                        for alb in albums_list_resp.json().get("data", [])[:1]:
                            alb_detail = await client.get(f"https://api.deezer.com/album/{alb['id']}")
                            ad = alb_detail.json()
                            related_albums.append({
                                "item_id": str(ad["id"]),
                                "title": ad.get("title", ""),
                                "poster_url": ad.get("cover_medium", ""),
                                "genre": [genre],
                                "artist": ad.get("artist", {}).get("name", ""),
                                "description": ad.get("title", ""),
                                "detail_url": ad.get("link", ""),
                                "provider_url": ad.get("link", ""),
                                "explanation": f"Recommended because the album genre '{genre}' matches the movie genre."
                            })
    return {
        "books": related_books[:3],
        "albums": related_albums[:3]
    }