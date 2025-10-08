from fastapi import APIRouter
from database import supabase

router = APIRouter()

@router.get("/api/dashboard")
async def user_dashboard(user_id: str):
    dashboard = {}
    for category in ["movie", "book", "album"]:
        resp = supabase.table("user_recommendations") \
            .select("recommended_id", "title", "genre", "language", "cover_url", "author_artist", "rating", "explanation", "created_at") \
            .eq("user_id", user_id) \
            .eq("category", category) \
            .order("created_at", desc=True) \
            .limit(30) \
            .execute()
        dashboard[category + "s"] = resp.data if resp.data else []
    return {"dashboard": dashboard}