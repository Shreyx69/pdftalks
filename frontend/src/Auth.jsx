import { useState } from "react";
import { BrainCircuit, Loader2 } from "lucide-react";

import { apiFetch, readError, describeError } from "./api";

export default function Auth({ onAuth, onCancel, notice }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    setLoading(true);

    try {
      const response = await apiFetch(
        `/api/auth/${mode === "login" ? "login" : "signup"}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email: email.trim(), password }),
        }
      );

      if (!response.ok) {
        throw new Error(
          await readError(response, "Something went wrong. Please try again.")
        );
      }

      onAuth(await response.json());
    } catch (err) {
      setError(describeError(err, "Something went wrong. Please try again."));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <form className="auth-card" onSubmit={submit}>
        <div className="auth-brand">
          <div className="brand-icon">
            <BrainCircuit size={23} />
          </div>

          <div>
            <h2 className="auth-title">
              Pdf<span>Talks</span>
            </h2>
            <small>AI KNOWLEDGE SPACE</small>
          </div>
        </div>

        <div className="auth-tabs">
          <button
            type="button"
            className={mode === "login" ? "active" : ""}
            onClick={() => {
              setMode("login");
              setError("");
            }}
          >
            Sign in
          </button>

          <button
            type="button"
            className={mode === "signup" ? "active" : ""}
            onClick={() => {
              setMode("signup");
              setError("");
            }}
          >
            Create account
          </button>
        </div>

        {notice && <p className="auth-notice">{notice}</p>}

        {error && <div className="auth-error">{error}</div>}

        <label className="auth-field">
          <span>Email</span>
          <input
            type="email"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
            required
          />
        </label>

        <label className="auth-field">
          <span>Password</span>
          <input
            type="password"
            placeholder="At least 8 characters"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete={mode === "login" ? "current-password" : "new-password"}
            minLength={8}
            maxLength={64}
            required
          />
        </label>

        <button className="auth-submit" type="submit" disabled={loading}>
          {loading && <Loader2 size={16} className="spin" />}
          {mode === "login" ? "Sign in" : "Create free account"}
        </button>

        <p className="auth-note">
          Free plan: 3 PDFs and 20 questions per day.
        </p>

        {onCancel && (
          <button type="button" className="auth-back" onClick={onCancel}>
            Back to my account
          </button>
        )}
      </form>
    </div>
  );
}
