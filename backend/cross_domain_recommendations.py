import os
from fastapi import FastAPI, Query
from typing import Dict, Any
import httpx
import asyncpg

app = FastAPI()

TMDB_KEY = os.environ["TMDB_API_KEY"]
GBOOKS_KEY = os.environ["GOOGLE_BOOKS_API_KEY"]
DEEZER_KEY = os.environ.get("DEEZER_API_KEY", "")
DATABASE_URL = os.environ["DATABASE_URL"]

async def get_pgpool():
    return await asyncpg.create_pool(DATABASE_URL)

@app.get("/api/user/cross-recommend")
async def cross_recommend(
    user_id: str,
    item_id: str,
    item_type: str  # 'movie', 'book', or 'album'
):
    pool = await get_pgpool()
    async with pool.acquire() as conn:
        # 1. Get the clicked item from user_recommendations table to extract genres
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

        # If the clicked item is a movie, fetch books and albums based on genre
        if item_type == "movie":
            # Fetch books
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
                        # Placeholder explanation
                        "explanation": f"Recommended because it shares genre '{genre}' with '{title}'."
                    })
            # Fetch albums (Deezer)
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
                                # Placeholder explanation
                                "explanation": f"Recommended because the album genre '{genre}' matches the movie genre."
                            })

        # (You can add similar logic for when the clicked item is a book or album)

    # Limit results
    return {
        "books": related_books[:3],
        "albums": related_albums[:3]
    }