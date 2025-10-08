from database import supabase
from typing import List, Dict
import time

def store_user_recommendations(user_id: str, category: str, recommendations: List[Dict]):
    """
    Store recommendations for a user in Supabase.
    Each recommendation dict must have: recommended_id, title, genre, language, cover_url, author_artist, rating, explanation.
    """
    rows = []
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    for rec in recommendations:
        row = {
            "user_id": user_id,
            "category": category,
            "recommended_id": rec.get("recommended_id"),
            "title": rec.get("title"),
            "genre": rec.get("genre"),
            "language": rec.get("language"),
            "cover_url": rec.get("cover_url"),
            "author_artist": rec.get("author_artist", ""),
            "rating": rec.get("rating", None),
            "explanation": rec.get("explanation", ""),
            "created_at": now
        }
        rows.append(row)
    # Bulk insert into Supabase
    response = supabase.table("user_recommendations").insert(rows).execute()
    return response