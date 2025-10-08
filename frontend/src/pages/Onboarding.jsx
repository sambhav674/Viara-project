import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { supabase } from "../supabaseClient";

// Tailored genre lists for each domain (expand as needed)
const movieGenres = [
  "Action", "Comedy", "Drama", "Horror", "Romance", "Sci-Fi", "Thriller", "Animation", "Adventure", "Documentary"
];
const bookGenres = [
  "Mystery", "History", "Fiction", "Biography", "Romance", "Fantasy", "Self-Help", "Health", "Business", "Children"
];

// --- Use Spotify-friendly genres and languages for Albums ---
const albumGenres = [
  "pop", "rock", "hip-hop", "indie", "jazz", "classical", "bollywood", "punjabi",
    "tamil", "telugu", "malayalam", "kannada", "bengali", "marathi", "gujarati",
    "hindi", "devotional", "ghazal", "electronic", "metal", "folk", "blues",
    "country", "r&b", "reggae", "dance", "soundtrack"
];
const albumLanguages = [
  "english", "hindi", "punjabi", "tamil", "telugu", "malayalam", "kannada", "bengali", "marathi", "gujarati"
];

const languagesList = [
  "English", "Hindi", "Telugu", "Tamil", "Spanish", "French", "German", "Kannada", "Malayalam"
];
const languageCodeMap = {
  "English": "en", "Hindi": "hi", "Telugu": "te", "Tamil": "ta", "Spanish": "es", "French": "fr",
  "German": "de", "Kannada": "kn", "Malayalam": "ml"
};

export default function Onboarding() {
  const [selectedMovieGenres, setSelectedMovieGenres] = useState([]);
  const [selectedMovieLanguages, setSelectedMovieLanguages] = useState([]);
  const [selectedBookGenres, setSelectedBookGenres] = useState([]);
  const [selectedBookLanguages, setSelectedBookLanguages] = useState([]);
  const [selectedAlbumGenres, setSelectedAlbumGenres] = useState([]);
  const [selectedAlbumLanguages, setSelectedAlbumLanguages] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  async function handleSubmit(e) {
    e.preventDefault();
    setError(""); // Clear previous error

    if (
      selectedMovieGenres.length < 2 || selectedMovieLanguages.length < 2 ||
      selectedBookGenres.length < 2 || selectedBookLanguages.length < 2 ||
      selectedAlbumGenres.length < 2 || selectedAlbumLanguages.length < 2
    ) {
      setError("Please select at least 2 genres and 2 languages for each category (movies, books, albums) to continue.");
      return;
    }

    setLoading(true);
    const { data: { user }, error: userError } = await supabase.auth.getUser();
    if (!user || userError) {
      setError("User not found. Please sign in again.");
      setLoading(false);
      return;
    }

    // Convert languages to codes (for movies/books)
    const movieLangCodes = selectedMovieLanguages.map(l => languageCodeMap[l]);
    const bookLangCodes = selectedBookLanguages.map(l => languageCodeMap[l]);
    // For albums, keep names as selected (Spotify-friendly, e.g. "Hindi", "Telugu", etc.)
    const albumLangNames = selectedAlbumLanguages;

    // Update user preferences directly in Supabase users table
    const { error: updateError } = await supabase
      .from("users")
      .update({
        movie_genres: selectedMovieGenres,
        movie_languages: movieLangCodes,
        book_genres: selectedBookGenres,
        book_languages: bookLangCodes,
        album_genres: selectedAlbumGenres,
        album_languages: albumLangNames,
      })
      .eq("id", user.id);

    if (updateError) {
      setError("Failed to save preferences. Please try again.");
      setLoading(false);
      return;
    }

    // === Backend API call to trigger recommendation workflow ===
    try {
      const backendRes = await fetch('http://localhost:8000/api/user/onboarding-complete', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: user.id,
          email: user.email,
          movie_genres: selectedMovieGenres,
          book_genres: selectedBookGenres,
          album_genres: selectedAlbumGenres,
          movie_languages: movieLangCodes,
          book_languages: bookLangCodes,
          album_languages: albumLangNames,
        }),
      });

      if (!backendRes.ok) {
        setError("Failed to start recommendations. Please try again.");
        setLoading(false);
        return;
      }
    // eslint-disable-next-line no-unused-vars
    } catch (err) {
      setError("Backend error. Please try again.");
      setLoading(false);
      return;
    }

    setLoading(false);

    // Redirect to signup success or dashboard
    navigate("/signup-success");
  }

  return (
    <div className="min-h-screen w-full flex items-center justify-center bg-gradient-to-tr from-[#181314] via-[#222] to-[#1793d1]/30 transition-all duration-500 relative overflow-hidden">
      <div className="bg-[#181314]/80 w-full max-w-2xl rounded-xl shadow-2xl px-8 py-10 flex flex-col backdrop-blur-md border border-[#1793d1]/30 mt-8 mb-12">
        <h2 className="text-4xl font-extrabold text-[#1793d1] mb-2 text-center">Personalize Your Experience</h2>
        <p className="text-center text-gray-300 mb-6 text-lg">
          Select your favorite genres and languages for each category
        </p>
        <form className="flex flex-col gap-8" onSubmit={handleSubmit}>
          <CategorySelect
            title="Movies"
            genres={movieGenres}
            selectedGenres={selectedMovieGenres}
            setSelectedGenres={setSelectedMovieGenres}
            languages={languagesList}
            selectedLanguages={selectedMovieLanguages}
            setSelectedLanguages={setSelectedMovieLanguages}
          />
          <CategorySelect
            title="Books"
            genres={bookGenres}
            selectedGenres={selectedBookGenres}
            setSelectedGenres={setSelectedBookGenres}
            languages={languagesList}
            selectedLanguages={selectedBookLanguages}
            setSelectedLanguages={setSelectedBookLanguages}
          />
          <CategorySelect
            title="Albums"
            genres={albumGenres}
            selectedGenres={selectedAlbumGenres}
            setSelectedGenres={setSelectedAlbumGenres}
            languages={albumLanguages}
            selectedLanguages={selectedAlbumLanguages}
            setSelectedLanguages={setSelectedAlbumLanguages}
          />
          <button
            type="submit"
            className={`w-full py-4 rounded-2xl bg-[#1793d1] text-white font-bold text-[1.4rem] mt-2 shadow hover:bg-[#106fa0] hover:scale-105 focus:scale-105 transition-all active:bg-[#106fa0]${loading ? " opacity-70 cursor-not-allowed" : ""}`}
            disabled={loading}
          >
            {loading ? "Saving..." : "Save & Continue"}
          </button>
          {error && (
            <p className="text-red-500 text-center mt-2">{error}</p>
          )}
        </form>
        <p className="text-xs text-center text-gray-400 mt-4">
          Powered by Google Gemini
        </p>
      </div>
    </div>
  );
}

function CategorySelect({
  title,
  genres,
  selectedGenres,
  setSelectedGenres,
  languages,
  selectedLanguages,
  setSelectedLanguages
}) {
  return (
    <div>
      <h3 className="text-2xl font-bold text-[#1793d1] mb-2">{title}</h3>
      <div className="mb-4">
        <span className="font-semibold text-white block mb-1">Genres</span>
        <div className="flex flex-wrap gap-2">
          {genres.map(genre => (
            <button
              key={genre}
              type="button"
              className={`rounded-lg px-4 py-2 font-medium transition-all
                ${selectedGenres.includes(genre)
                  ? "bg-[#1793d1] text-white border-2 border-[#1793d1]"
                  : "bg-gray-700 text-gray-200 hover:bg-[#1793d1] hover:text-white"}
              `}
              onClick={() => setSelectedGenres(
                selectedGenres.includes(genre)
                  ? selectedGenres.filter(g => g !== genre)
                  : [...selectedGenres, genre]
              )}
            >
              {genre}
            </button>
          ))}
        </div>
        <div className="text-gray-400 text-sm mt-2">{selectedGenres.length} selected</div>
      </div>
      <div>
        <span className="font-semibold text-white block mb-1">Languages</span>
        <div className="flex flex-wrap gap-2">
          {languages.map(lang => (
            <button
              key={lang}
              type="button"
              className={`rounded-full px-4 py-2 font-medium transition-all
                ${selectedLanguages.includes(lang)
                  ? "bg-[#1793d1] text-white border-2 border-[#1793d1]"
                  : "bg-gray-700 text-gray-200 hover:bg-[#1793d1] hover:text-white"}
              `}
              onClick={() => setSelectedLanguages(
                selectedLanguages.includes(lang)
                  ? selectedLanguages.filter(l => l !== lang)
                  : [...selectedLanguages, lang]
              )}
            >
              {lang}
            </button>
          ))}
        </div>
        <div className="text-gray-400 text-sm mt-2">{selectedLanguages.length} selected</div>
      </div>
    </div>
  );
}