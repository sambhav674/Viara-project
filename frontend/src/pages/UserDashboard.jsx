import React, { useEffect, useState, useRef } from "react";
import { supabase } from "../supabaseClient";
import { useNavigate } from "react-router-dom";

// TMDb genre mapping (extend as needed)
const TMDB_GENRE_MAP = {
  28: "Action", 12: "Adventure", 16: "Animation", 18: "Drama", 80: "Crime",
  10749: "Romance", 14: "Fantasy", 53: "Thriller", 35: "Comedy", 10402: "Music",
  9648: "Mystery", 27: "Horror", 36: "History", 878: "Sci-Fi", 10752: "War",
  37: "Western", 10751: "Family"
};

const PAGE_SIZE = 5;
const MAX_REFRESH = 5; // 5 refreshes = 6 pages (initial + 5 refreshes)

export default function UserDashboard() {
  const [recs, setRecs] = useState({ movies: [], books: [], albums: [] });
  const [loading, setLoading] = useState(true);
  const [regenLoading, setRegenLoading] = useState(false);
  const [modal, setModal] = useState({ open: false, item: null, cross: null, type: null });
  const [userName, setUserName] = useState("");
  const [pageIdx, setPageIdx] = useState({ movies: 0, books: 0, albums: 0 });
  const navigate = useNavigate();
  const userIdRef = useRef(null);

  useEffect(() => {
    (async () => {
      const { data: { user } } = await supabase.auth.getUser();
      if (!user) {
        navigate("/login");
        return;
      }
      userIdRef.current = user.id;
      setUserName(
        user.user_metadata?.first_name ||
        user.user_metadata?.full_name ||
        user.email
      );
      await fetchAllRecs();
    })();
     
  }, [navigate]);

  async function fetchAllRecs() {
    setLoading(true);
    const resp = await fetch(`http://localhost:8000/api/user/recommendations?user_id=${userIdRef.current}`);
    const data = await resp.json();
    setRecs(data);
    setLoading(false);
    setPageIdx({ movies: 0, books: 0, albums: 0 }); // reset pages on reload
  }

  async function handleRegenerate() {
    setRegenLoading(true);
    await fetch(`http://localhost:8000/api/user/regenerate_recommendations`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: userIdRef.current })
    });
    await fetchAllRecs();
    setRegenLoading(false);
  }

  function handleRefresh(section) {
    setPageIdx(idx => {
      const maxPages = Math.ceil((recs[section]?.length || 0) / PAGE_SIZE);
      const nextPage = idx[section] + 1;
      if (nextPage >= maxPages || nextPage > MAX_REFRESH) return idx;
      return { ...idx, [section]: nextPage };
    });
  }

  function handleCardClick(type, item) {
    setModal({ open: true, type, item, cross: null });
    if (item.item_id && type === "movie") {
      fetch(
        `http://localhost:8000/api/user/cross-recommend?user_id=${userIdRef.current}&item_id=${item.item_id}&item_type=movie`
      )
        .then(resp => resp.json())
        .then(data => setModal(m => ({ ...m, cross: data })));
    }
    // Add similar cross-domain fetches for book/album if needed
  }

  if (loading)
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#181314]">
        <div className="text-white text-xl">Loading recommendations...</div>
      </div>
    );

  return (
    <div className="bg-[#181314] min-h-screen px-2 md:px-6 py-6 transition-all duration-300">
      {/* Greeting and Mode toggle */}
      <div className="bg-[#232323] rounded-xl p-6 mb-8 flex flex-col md:flex-row md:items-center md:justify-between shadow-lg">
        <div>
          <div className="text-2xl font-bold text-white mb-1">Welcome back, {userName}!</div>
          <div className="text-gray-300 mt-1 text-md">
            Discover your next favorite movie, book, or song with AI-powered recommendations.
          </div>
        </div>
        <div className="flex gap-4 mt-4 md:mt-0">
          <button className="bg-[#1793d1] text-white px-4 py-2 rounded-2xl font-semibold shadow hover:bg-[#106fa0] focus:outline-none">
            Discovery Mode
          </button>
          <button
            onClick={handleRegenerate}
            className="bg-[#232323] border border-[#1793d1] text-[#1793d1] px-4 py-2 rounded-2xl font-semibold shadow hover:bg-[#1793d1] hover:text-white focus:outline-none"
            disabled={regenLoading}
            style={{ minWidth: 180 }}
          >
            {regenLoading ? "Regenerating..." : "Regenerate Recommendations"}
          </button>
        </div>
      </div>

      <CardRow
        title="Movies for You"
        section="movies"
        items={recs.movies}
        pageIdx={pageIdx.movies}
        onRefresh={handleRefresh}
        onCardClick={item => handleCardClick("movie", item)}
        genreMap={TMDB_GENRE_MAP}
      />
      <CardRow
        title="Books to Explore"
        section="books"
        items={recs.books}
        pageIdx={pageIdx.books}
        onRefresh={handleRefresh}
        onCardClick={item => handleCardClick("book", item)}
      />
      <CardRow
        title="Albums for You"
        section="albums"
        items={recs.albums}
        pageIdx={pageIdx.albums}
        onRefresh={handleRefresh}
        onCardClick={item => handleCardClick("album", item)}
      />

      {modal.open &&
        <DetailModal
          item={modal.item}
          cross={modal.cross}
          type={modal.type}
          onClose={() => setModal({ open: false, item: null, cross: null, type: null })}
          genreMap={TMDB_GENRE_MAP}
        />}
    </div>
  );
}

function CardRow({ title, section, items, pageIdx, onRefresh, onCardClick, genreMap }) {
  const PAGE_SIZE = 5;
  const start = pageIdx * PAGE_SIZE;
  const data = items.slice(start, start + PAGE_SIZE);
  const maxPages = Math.ceil(items.length / PAGE_SIZE);
  const refreshDisabled = pageIdx + 1 >= maxPages || pageIdx >= MAX_REFRESH;

  return (
    <div className="mb-10">
      <div className="flex items-center justify-between mb-2">
        <div className="text-lg font-bold text-white flex items-center gap-2">
          {section === "movies" && <>🎬</>}
          {section === "books" && <>📚</>}
          {section === "albums" && <>🎵</>}
          {title}
        </div>
        
        <button
          title={refreshDisabled ? "Refresh limit reached" : "Next 5"}
          className={`text-sm px-3 py-1 rounded-lg border border-[#1793d1] text-[#1793d1] bg-[#181314] hover:bg-[#1793d1] hover:text-white transition ${
            refreshDisabled ? "opacity-50 cursor-not-allowed" : ""
          }`}
          onClick={() => onRefresh(section)}
          disabled={refreshDisabled}
        >
          Refresh
        </button>
      </div>
      <div
        className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-6"
        style={{ minHeight: "310px" }}
      >
        {data.map(item => (
          <div
            key={item.item_id}
            className="bg-[#232323] rounded-xl px-4 pt-4 pb-3 flex flex-col items-center cursor-pointer hover:ring-2 hover:ring-[#1793d1] relative shadow"
            onClick={() => onCardClick(item)}
            style={{ transition: "box-shadow 0.2s", minWidth: 0 }}
          >
            <div className="w-full flex justify-center items-center" style={{ aspectRatio: "3/4", background: "#181314" }}>
              <img
                src={item.poster_url || "https://via.placeholder.com/160x220?text=No+Image"}
                alt={item.title}
                className="max-h-56 w-auto object-contain rounded-lg"
                style={{ background: "#181314" }}
              />
            </div>
            <div className="font-semibold text-white mt-2 truncate w-full text-center">{item.title}</div>
            {/* Author for books */}
            {section === "books" && (
              <div className="text-gray-300 text-xs truncate w-full text-center">
                {item.author ? (Array.isArray(item.author) ? item.author.join(", ") : item.author) : ""}
              </div>
            )}
            {/* Genre names */}
            <div className="text-gray-400 text-xs truncate w-full text-center">
              {section === "movies" && Array.isArray(item.genre)
                ? item.genre.map(g => genreMap && genreMap[g] ? genreMap[g] : g).join(", ")
                : (item.genre || []).join(", ")
              }
            </div>
            {item.rating && (
              <div className="absolute top-4 right-4 bg-[#1793d1] text-white px-2 py-1 rounded-full text-xs font-bold shadow">
                ⭐ {item.rating}
              </div>
            )}
            {/* WHY THIS AI EXPLANATION */}
            {item.ai_explanation && (
              <div className="text-xs text-[#1793d1] mt-2 italic text-center">{item.ai_explanation}</div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

function DetailModal({ item, cross, type, onClose, genreMap }) {
  const genres = type === "movie"
    ? (Array.isArray(item.genre) ? item.genre.map(g => genreMap && genreMap[g] ? genreMap[g] : g) : [])
    : (item.genre || []);
  const authorOrDirector = type === "book"
    ? (item.author ? (Array.isArray(item.author) ? item.author.join(", ") : item.author) : "")
    : (item.director || item.artist || "");

  return (
    <div className="fixed inset-0 z-50 bg-black bg-opacity-70 flex items-center justify-center">
      <div className="bg-[#232323] rounded-xl p-6 w-full max-w-lg relative shadow-xl">
        <button onClick={onClose} className="absolute top-4 right-4 text-white text-2xl hover:text-[#1793d1]">&times;</button>
        <img
          src={item.poster_url || "https://via.placeholder.com/240x330?text=No+Image"}
          alt={item.title}
          className="w-48 h-72 object-contain rounded-xl mx-auto mb-4 bg-[#181314]"
        />
        <div className="text-2xl text-white font-bold mb-2">{item.title}</div>
        <div className="text-gray-400 text-sm mb-1">
          {genres.join(", ")}{genres.length > 0 && " | "}{Array.isArray(item.language) ? item.language.join(", ") : item.language}
        </div>
        {type === "book" && authorOrDirector && (
          <div className="text-gray-300 text-xs mb-1">by {authorOrDirector}</div>
        )}
        {type === "movie" && item.rating && (
          <div className="text-[#1793d1] font-bold mb-1">⭐ {item.rating}</div>
        )}
        <div className="text-gray-300 mb-2">{item.description}</div>
        {/* WHY THIS AI EXPLANATION */}
        {item.ai_explanation && (
          <div className="text-xs text-[#1793d1] mb-2 italic">{item.ai_explanation}</div>
        )}
        {/* Where to watch/read/listen */}
        {item.detail_url && (
          <a href={item.detail_url} target="_blank" rel="noopener noreferrer" className="text-[#1793d1] underline mt-2 block">
            {type === "movie"
              ? "Where to watch"
              : type === "book"
              ? "Where to read"
              : "Where to listen"}
          </a>
        )}
        {/* Cross-domain recommendations */}
        {cross && (
          <div>
            {cross.books && cross.books.length > 0 && (
              <div className="mt-4">
                <div className="text-[#1793d1] font-bold mb-1">Related Book</div>
                <div className="flex gap-3 overflow-x-auto">
                  {cross.books.map(b => (
                    <a
                      href={b.detail_url}
                      key={b.item_id}
                      className="bg-[#181314] p-2 rounded w-28 flex-shrink-0 text-xs hover:ring-1 hover:ring-[#1793d1]"
                      target="_blank" rel="noopener noreferrer"
                    >
                      <img src={b.poster_url || "https://via.placeholder.com/80x110?text=No+Image"} alt={b.title} className="w-full h-20 object-contain rounded"/>
                      <div className="text-white font-semibold truncate mt-1">{b.title}</div>
                      <div className="text-gray-400 text-xs truncate">{b.author ? (Array.isArray(b.author) ? b.author.join(", ") : b.author) : ""}</div>
                      <div className="text-gray-400 text-xs truncate">{(b.genre || []).join(", ")}</div>
                      {b.explanation && <div className="text-gray-500 text-xs mt-1">{b.explanation}</div>}
                    </a>
                  ))}
                </div>
              </div>
            )}
            {cross.albums && cross.albums.length > 0 && (
              <div className="mt-4">
                <div className="text-[#1793d1] font-bold mb-1">Related Album</div>
                <div className="flex gap-3 overflow-x-auto">
                  {cross.albums.map(a => (
                    <a
                      href={a.detail_url}
                      key={a.item_id}
                      className="bg-[#181314] p-2 rounded w-28 flex-shrink-0 text-xs hover:ring-1 hover:ring-[#1793d1]"
                      target="_blank" rel="noopener noreferrer"
                    >
                      <img src={a.poster_url || "https://via.placeholder.com/80x80?text=No+Image"} alt={a.title} className="w-full h-20 object-contain rounded"/>
                      <div className="text-white font-semibold truncate mt-1">{a.title}</div>
                      <div className="text-gray-400 text-xs truncate">{a.artist || ""}</div>
                      <div className="text-gray-400 text-xs truncate">{(a.genre || []).join(", ")}</div>
                      {a.explanation && <div className="text-gray-500 text-xs mt-1">{a.explanation}</div>}
                    </a>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}