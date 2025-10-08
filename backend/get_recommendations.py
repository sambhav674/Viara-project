import os
from fastapi import FastAPI, HTTPException, Query
from typing import List, Dict, Any
import asyncpg

app = FastAPI()

DATABASE_URL = os.environ["DATABASE_URL"]

async def get_pgpool():
    return await asyncpg.create_pool(DATABASE_URL)

@app.get("/api/user/recommendations")
async def get_user_recommendations(user_id: str):
    pool = await get_pgpool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT item_id, item_type, title, poster_url, genre, language, rating, description, detail_url, provider_url, explanation
            FROM user_recommendations
            WHERE user_id = $1
            ORDER BY item_type, created_at DESC
        """, user_id)
    # Group by type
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