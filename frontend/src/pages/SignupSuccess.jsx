import { useNavigate } from "react-router-dom";

export default function SignupSuccess() {
  const navigate = useNavigate();

  return (
    <div
      style={{
        display: "flex",
        minHeight: "100vh",
        alignItems: "center",
        justifyContent: "center",
        background: "linear-gradient(135deg,#181314 0%,#222 70%,#1793d1 100%)",
      }}
    >
      <div
        style={{
          background: "rgba(24,19,20,0.85)",
          padding: "2.5em 2em",
          borderRadius: "1.2em",
          boxShadow: "0 2px 32px rgba(23,147,209,0.12)",
          textAlign: "center",
          minWidth: "320px",
        }}
      >
        <h2 style={{ fontSize: "2.2em", fontWeight: 800, color: "#1793d1", marginBottom: "0.5em" }}>
          Sign up successful!
        </h2>
        <p style={{ color: "#f0f0f0", marginBottom: "2em" }}>
          Go to login page and start fresh!
        </p>
        <button
          style={{
            padding: "0.85em 2.5em",
            fontSize: "1.2em",
            fontWeight: 700,
            borderRadius: "0.9em",
            background: "#1793d1",
            color: "#fff",
            border: "none",
            cursor: "pointer",
            boxShadow: "0 2px 8px rgba(23,147,209,0.12)",
            transition: "background 0.2s, transform 0.2s",
          }}
          onClick={() => navigate("/login")}
          onMouseDown={e => e.preventDefault()}
        >
          Go to Login
        </button>
      </div>
    </div>
  );
}