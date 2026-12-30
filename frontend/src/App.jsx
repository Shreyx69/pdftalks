import { useCallback, useEffect, useRef, useState } from "react";
import {
  BrainCircuit,
  Plus,
  MessageSquare,
  FileText,
  Settings,
  Upload,
  Send,
  Menu,
  X,
  Sparkles,
  Trash2,
  ArrowUpRight,
  Loader2,
  LogOut,
} from "lucide-react";

import Markdown from "./Markdown";
import Auth from "./Auth";
import AccountMenu from "./AccountMenu";
import {
  API_URL,
  apiFetch,
  clearToken,
  getAccounts,
  removeAccount,
  removeAllAccounts,
  saveAccount,
  describeError,
  getToken,
  readError,
  setToken,
  setUnauthorizedHandler,
} from "./api";
import "./App.css";
import "./sidebar.css";

const HISTORY_LIMIT = 6;

// ---------- helpers ----------

const formatSize = (bytes = 0) =>
  bytes >= 1024 * 1024
    ? `${(bytes / 1024 / 1024).toFixed(2)} MB`
    : `${Math.max(1, Math.round(bytes / 1024))} KB`;

const formatDate = (value) => {
  if (!value) return "";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? ""
    : date.toLocaleDateString(undefined, {
        day: "numeric",
        month: "short",
        year: "numeric",
      });
};

const documentMeta = (doc) =>
  [
    `${doc.pages} page${doc.pages === 1 ? "" : "s"}`,
    formatSize(doc.size),
    formatDate(doc.uploaded_at),
  ]
    .filter(Boolean)
    .join(" · ");

const percent = (used, max) =>
  `${Math.min(100, Math.round((used / Math.max(max, 1)) * 100))}%`;

const barClass = (used, max) =>
  used >= max ? "full" : used >= max * 0.8 ? "warn" : "";

// ---------- workspace (only shown when signed in) ----------

function Workspace({ user, onLogout, onLogoutAll, onSwitch, onAddAccount }) {
  const limits = user.limits;

  const [documents, setDocuments] = useState([]);
  const [docsLoading, setDocsLoading] = useState(true);
  const [selectedDocIds, setSelectedDocIds] = useState([]);
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [activeTab, setActiveTab] = useState("dashboard");
  const [mobileMenu, setMobileMenu] = useState(false);
  const [error, setError] = useState("");
  const [online, setOnline] = useState(true);
  const [questionsToday, setQuestionsToday] = useState(
    user.usage?.questions_today ?? 0
  );

  const bottomRef = useRef(null);

  // LOAD DOCUMENTS FROM THE BACKEND
  const loadDocuments = useCallback(async () => {
    try {
      const response = await apiFetch("/api/documents");

      if (!response.ok) {
        throw new Error(
          await readError(response, "Could not load your documents.")
        );
      }

      const data = await response.json();
      setDocuments(data.documents || []);
      setOnline(true);
    } catch (err) {
      setOnline(false);
      setError(describeError(err, "Could not load your documents."));
    } finally {
      setDocsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDocuments();
  }, [loadDocuments]);

  // KEEP THE CHAT SCROLLED TO THE NEWEST MESSAGE
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  // PDF UPLOAD
  const handleUpload = async (event) => {
    const files = Array.from(event.target.files || []);

    if (!files.length) return;

    setUploading(true);
    setError("");

    try {
      let count = documents.length;

      for (const file of files) {
        if (count >= limits.docs) {
          throw new Error(
            `Your ${user.plan} plan allows ${limits.docs} PDFs. Delete one to upload another.`
          );
        }

        if (file.size > limits.file_mb * 1024 * 1024) {
          throw new Error(
            `${file.name} is larger than ${limits.file_mb} MB.`
          );
        }

        const formData = new FormData();
        formData.append("file", file);

        const response = await apiFetch("/api/upload", {
          method: "POST",
          body: formData,
        });

        if (!response.ok) {
          throw new Error(
            await readError(response, `Upload failed for ${file.name}`)
          );
        }

        const data = await response.json();
        count += 1;

        if (data.document) {
          setDocuments((previous) => [
            data.document,
            ...previous.filter((doc) => doc.id !== data.document.id),
          ]);
        }
      }
    } catch (err) {
      setError(describeError(err, "Something went wrong during upload."));
    } finally {
      setUploading(false);
      event.target.value = "";
    }
  };

  // DELETE DOCUMENT
  const deleteDocument = async (doc) => {
    const confirmed = window.confirm(
      `Delete "${doc.filename}"? It will be removed from your knowledge base.`
    );

    if (!confirmed) return;

    setError("");

    try {
      const response = await apiFetch(
        `/api/documents/${encodeURIComponent(doc.id)}`,
        { method: "DELETE" }
      );

      if (!response.ok) {
        throw new Error(
          await readError(response, "Could not delete the document.")
        );
      }

      setDocuments((previous) => previous.filter((d) => d.id !== doc.id));
      setSelectedDocIds((previous) => previous.filter((id) => id !== doc.id));
    } catch (err) {
      setError(describeError(err, "Could not delete the document."));
    }
  };

  // CHOOSE WHICH PDFs THE CHAT SEARCHES
  const toggleDocument = (id) => {
    setSelectedDocIds((previous) =>
      previous.includes(id)
        ? previous.filter((docId) => docId !== id)
        : [...previous, id]
    );
  };

  const chatWithDocument = (id) => {
    setSelectedDocIds([id]);
    setActiveTab("chat");
  };

  // AI CHAT
  const handleSend = async () => {
    if (!question.trim() || loading) return;

    const userQuestion = question.trim();

    const history = messages
      .filter((message) => !message.isError)
      .slice(-HISTORY_LIMIT)
      .map(({ role, content }) => ({ role, content }));

    setMessages((previous) => [
      ...previous,
      { role: "user", content: userQuestion },
    ]);

    setQuestion("");
    setLoading(true);
    setError("");

    try {
      const response = await apiFetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: userQuestion,
          doc_ids: selectedDocIds.length ? selectedDocIds : null,
          history,
        }),
      });

      if (!response.ok) {
        throw new Error(
          await readError(response, "Failed to get AI response.")
        );
      }

      const data = await response.json();
      setOnline(true);

      if (data.usage) setQuestionsToday(data.usage.questions_today);

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: data.answer || "No answer received.",
          sources: data.sources || [],
        },
      ]);
    } catch (err) {
      setError(describeError(err, "Unable to connect to the backend."));

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: "Something went wrong. Please try again.",
          isError: true,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  // NEW CHAT
  const newChat = () => {
    setMessages([]);
    setQuestion("");
    setError("");
    setActiveTab("chat");
  };

  const totalPages = documents.reduce((sum, doc) => sum + (doc.pages || 0), 0);

  // ONE DOCUMENT ROW (dashboard + documents page)
  const renderDocumentRow = (doc) => (
    <div className="document-row" key={doc.id}>
      <FileText size={20} />

      <div className="document-info">
        <h4>{doc.filename}</h4>
        <span>{documentMeta(doc)}</span>
      </div>

      <div className="document-actions">
        <span className="document-status">Ready</span>

        <button className="doc-ask" onClick={() => chatWithDocument(doc.id)}>
          <MessageSquare size={13} />
          Ask
        </button>

        <button onClick={() => deleteDocument(doc)} title="Delete document">
          <Trash2 size={17} />
        </button>
      </div>
    </div>
  );

  const renderDocuments = (limit) => {
    if (docsLoading) {
      return <p className="empty-documents">Loading documents...</p>;
    }

    if (documents.length === 0) {
      return <p className="empty-documents">No documents uploaded yet.</p>;
    }

    return documents.slice(0, limit).map(renderDocumentRow);
  };

  return (
    <div className="app-container">

      {/* SIDEBAR */}

      <aside className={`sidebar ${mobileMenu ? "sidebar-open" : ""}`}>

        <div className="brand">
          <div className="brand-icon">
            <BrainCircuit size={23} />
          </div>

          <div>
            <h2>Pdf<span>Talks</span></h2>
            <small>AI KNOWLEDGE SPACE</small>
          </div>

          <button
            className="sidebar-close"
            onClick={() => setMobileMenu(false)}
          >
            <X size={19} />
          </button>
        </div>

        <button className="new-chat" onClick={newChat}>
          <Plus size={18} />
          New conversation
        </button>

        <div className="sidebar-section">
          <p className="sidebar-label">WORKSPACE</p>

          <button
            className={`menu-item ${activeTab === "dashboard" ? "active" : ""}`}
            onClick={() => setActiveTab("dashboard")}
          >
            <FileText size={18} />
            Dashboard
          </button>

          <button
            className={`menu-item ${activeTab === "chat" ? "active" : ""}`}
            onClick={() => setActiveTab("chat")}
          >
            <MessageSquare size={18} />
            AI Chat
          </button>

          <button
            className={`menu-item ${activeTab === "documents" ? "active" : ""}`}
            onClick={() => setActiveTab("documents")}
          >
            <FileText size={18} />
            Documents
            <span className="menu-count">{documents.length}</span>
          </button>
        </div>

        <div className="sidebar-section">
          <p className="sidebar-label">PREFERENCES</p>

          <button
            className={`menu-item ${activeTab === "settings" ? "active" : ""}`}
            onClick={() => setActiveTab("settings")}
          >
            <Settings size={18} />
            Settings
          </button>
        </div>

        <div className="sidebar-bottom">

          <div className="usage-card">
            <span className="plan-badge">{user.plan} plan</span>

            <div className="usage-row">
              <span>Questions today</span>
              <span>{questionsToday}/{limits.questions_per_day}</span>
            </div>
            <div className={`usage-bar ${barClass(questionsToday, limits.questions_per_day)}`}>
              <div style={{ width: percent(questionsToday, limits.questions_per_day) }} />
            </div>

            <div className="usage-row">
              <span>PDFs</span>
              <span>{documents.length}/{limits.docs}</span>
            </div>
            <div className={`usage-bar ${barClass(documents.length, limits.docs)}`}>
              <div style={{ width: percent(documents.length, limits.docs) }} />
            </div>
          </div>

          <button className="signout" onClick={onLogout}>
            <LogOut size={16} />
            Sign out
          </button>

          <div className="sidebar-status">
            <span className={`status-dot ${online ? "" : "offline"}`}></span>
            {online ? "AI Engine Connected" : "Backend offline"}
          </div>

          <p>Powered by Groq + RAG</p>
        </div>

      </aside>

      {/* MAIN CONTENT */}

      <main className="main-content">

        <header className="topbar">

          <button
            className="mobile-menu-button"
            onClick={() => setMobileMenu(true)}
          >
            <Menu size={21} />
          </button>

          <div className="breadcrumb">
            Workspace <span>/</span>
            <strong>
              {activeTab.charAt(0).toUpperCase() + activeTab.slice(1)}
            </strong>
          </div>

          <div className="topbar-right">
            <div className="ai-status">
              <span className={`status-dot ${online ? "" : "offline"}`}></span>
              {online ? "AI Online" : "Offline"}
            </div>

            <AccountMenu
              user={user}
              onSwitch={onSwitch}
              onAddAccount={onAddAccount}
              onLogout={onLogout}
              onLogoutAll={onLogoutAll}
            />
          </div>

        </header>

        {error && (
          <div className="error-banner">
            {error}
            <button onClick={() => setError("")}>
              <X size={16} />
            </button>
          </div>
        )}

        {/* DASHBOARD */}

        {activeTab === "dashboard" && (

          <section className="dashboard">

            <div className="hero">

              <div className="hero-content">

                <div className="hero-badge">
                  <Sparkles size={14} />
                  YOUR AI KNOWLEDGE ASSISTANT
                </div>

                <h1>
                  Your documents.
                  <br />
                  <span>Your intelligence.</span>
                </h1>

                <p>
                  Upload your PDFs and have intelligent conversations
                  with your documents. Get accurate answers powered
                  by AI and RAG.
                </p>

                <button
                  className="hero-button"
                  onClick={() => setActiveTab("chat")}
                >
                  Start conversation
                  <ArrowUpRight size={17} />
                </button>

              </div>

            </div>

            {/* STATISTICS */}

            <div className="stats-grid">

              <div className="stat-card">
                <div className="stat-icon blue">
                  <FileText size={21} />
                </div>

                <div>
                  <p>Total documents</p>
                  <h2>{documents.length}</h2>
                  <span>Your uploaded PDFs</span>
                </div>
              </div>

              <div className="stat-card">
                <div className="stat-icon purple">
                  <MessageSquare size={21} />
                </div>

                <div>
                  <p>Pages indexed</p>
                  <h2>{totalPages}</h2>
                  <span>Searchable by AI</span>
                </div>
              </div>

              <div className="stat-card">
                <div className="stat-icon green">
                  <BrainCircuit size={21} />
                </div>

                <div>
                  <p>AI Status</p>
                  <h2>{online ? "Online" : "Offline"}</h2>
                  <span>
                    {online ? "RAG engine ready" : "Backend unreachable"}
                  </span>
                </div>
              </div>

            </div>

            {/* UPLOAD */}

            <div className="upload-section">

              <div className="section-title">
                <h2>Upload documents</h2>
              </div>

              <div className="upload-dropzone">

                <div className="upload-icon">
                  <Upload size={25} />
                </div>

                <h2>Bring your knowledge to AI</h2>

                <p>
                  Upload your PDF documents and start asking questions.
                </p>

                <label className="upload-button">
                  {uploading ? (
                    <>
                      <Loader2 size={16} className="spin" />
                      Uploading...
                    </>
                  ) : (
                    <>
                      <Plus size={17} />
                      Choose PDF
                    </>
                  )}

                  <input
                    type="file"
                    accept=".pdf,application/pdf"
                    multiple
                    hidden
                    onChange={handleUpload}
                    disabled={uploading}
                  />
                </label>

                <small>
                  PDF FILES ONLY · MAX {limits.file_mb} MB · {limits.docs} PDFs ON YOUR PLAN
                </small>

              </div>

            </div>

            {/* DOCUMENT LIST */}

            <div className="documents-section">

              <div className="documents-header">
                <div className="section-title">
                  <h2>Recent documents</h2>
                  <span className="document-count">
                    {documents.length}
                  </span>
                </div>
              </div>

              {renderDocuments(5)}

            </div>

          </section>
        )}

        {/* CHAT */}

        {activeTab === "chat" && (

          <section className="chat-page">

            <div className="chat-heading">
              <h1>AI Knowledge Assistant</h1>
              <p>Ask anything about your uploaded documents.</p>
            </div>

            <div className="chat-messages">

              {messages.length === 0 ? (
                <div className="chat-empty">
                  <div className="chat-bot-icon">
                    <BrainCircuit size={35} />
                  </div>

                  <h2>What would you like to know?</h2>

                  <p>
                    Ask questions, summarize documents, or extract
                    important information from your PDFs.
                  </p>
                </div>
              ) : (
                messages.map((message, index) => (
                  <div
                    key={index}
                    className={`message ${message.role}`}
                  >
                    <div className="message-content">
                      {message.role === "assistant" ? (
                        <Markdown>{message.content}</Markdown>
                      ) : (
                        message.content
                      )}
                    </div>

                    {message.sources?.length > 0 && (
                      <div className="message-sources">
                        <strong>Sources</strong>
                        {[...new Set(message.sources)].map((source, i) => (
                          <p key={i}>
                            <FileText size={13} />
                            {source}
                          </p>
                        ))}
                      </div>
                    )}
                  </div>
                ))
              )}

              {loading && (
                <div className="loading-message">
                  <Loader2 size={18} className="spin" />
                  Thinking...
                </div>
              )}

              <div ref={bottomRef} />

            </div>

            {/* PDF PICKER */}

            {documents.length > 0 && (
              <div className="doc-picker">
                <span className="doc-picker-label">Ask in:</span>

                <button
                  className={`doc-chip ${
                    selectedDocIds.length === 0 ? "active" : ""
                  }`}
                  onClick={() => setSelectedDocIds([])}
                >
                  All documents
                </button>

                {documents.map((doc) => (
                  <button
                    key={doc.id}
                    className={`doc-chip ${
                      selectedDocIds.includes(doc.id) ? "active" : ""
                    }`}
                    onClick={() => toggleDocument(doc.id)}
                    title={doc.filename}
                  >
                    <FileText size={12} />
                    <span>{doc.filename}</span>
                  </button>
                ))}
              </div>
            )}

            {!docsLoading && documents.length === 0 && (
              <div className="chat-hint">
                No documents yet.{" "}
                <button onClick={() => setActiveTab("dashboard")}>
                  Upload a PDF
                </button>{" "}
                first, then ask away.
              </div>
            )}

            <div className="chat-input-area">

              <textarea
                placeholder="Ask anything about your PDFs..."
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    handleSend();
                  }
                }}
              />

              <div className="chat-input-footer">
                <span>
                  <Sparkles size={14} />
                  {selectedDocIds.length === 0
                    ? "Searching all documents"
                    : `Searching ${selectedDocIds.length} selected`}
                </span>

                <button
                  onClick={handleSend}
                  disabled={loading || !question.trim()}
                >
                  <Send size={16} />
                  Send
                </button>
              </div>

            </div>

          </section>
        )}

        {/* DOCUMENTS PAGE */}

        {activeTab === "documents" && (
          <section className="dashboard">
            <h1>Your documents</h1>
            <p>Manage your uploaded PDF files.</p>

            {renderDocuments()}
          </section>
        )}

        {/* SETTINGS */}

        {activeTab === "settings" && (
          <section className="dashboard">
            <h1>Settings</h1>
            <p>Your account and plan.</p>

            <div className="settings-card">
              <h3>Account</h3>

              <div className="account-row">
                <span>Email</span>
                <span>{user.email}</span>
              </div>
              <div className="account-row">
                <span>Plan</span>
                <span>{user.plan}</span>
              </div>
              <div className="account-row">
                <span>PDFs</span>
                <span>{documents.length} / {limits.docs}</span>
              </div>
              <div className="account-row">
                <span>Questions today</span>
                <span>{questionsToday} / {limits.questions_per_day}</span>
              </div>
              <div className="account-row">
                <span>Max file size</span>
                <span>{limits.file_mb} MB</span>
              </div>
            </div>

            <div className="settings-card">
              <h3>AI Engine</h3>
              <span
                className={`status-dot ${online ? "" : "offline"}`}
              ></span>
              {online ? "Connected" : "Offline"}
            </div>
          </section>
        )}

      </main>

    </div>
  );
}

// ---------- app: decides between login screen and workspace ----------

function App() {
  const [user, setUser] = useState(null);
  const [booting, setBooting] = useState(() => Boolean(getToken()));
  const [addingAccount, setAddingAccount] = useState(false);
  const [notice, setNotice] = useState("");

  // make another remembered account the active one
  const switchAccount = useCallback(async (account) => {
    try {
      const response = await fetch(`${API_URL}/api/auth/me`, {
        headers: { Authorization: `Bearer ${account.token}` },
      });

      if (response.status === 401) {
        removeAccount(account.id);
        setNotice(`Your session for ${account.email} expired. Sign in again.`);
        setAddingAccount(true);
        return;
      }

      if (!response.ok) throw new Error();

      const data = await response.json();
      setToken(account.token);
      setNotice("");
      setAddingAccount(false);
      setUser(data);
    } catch {
      window.alert("Could not switch account. Please try again.");
    }
  }, []);

  // sign out of the current account, then move to the next one if there is one
  const logout = useCallback(() => {
    const token = getToken();
    const current = getAccounts().find((item) => item.token === token);

    if (current) removeAccount(current.id);
    clearToken();
    setUser(null);

    const next = getAccounts()[0];
    if (next) switchAccount(next);
  }, [switchAccount]);

  const logoutAll = useCallback(() => {
    removeAllAccounts();
    clearToken();
    setUser(null);
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(logout);
  }, [logout]);

  // restore the session on page load
  useEffect(() => {
    const token = getToken();
    if (!token) return;

    let cancelled = false;

    (async () => {
      try {
        const response = await apiFetch("/api/auth/me");

        if (response.ok) {
          const data = await response.json();
          saveAccount(token, data);
          if (!cancelled) setUser(data);
        } else if (response.status === 401) {
          clearToken();
        }
      } catch {
        /* backend unreachable: fall through to the login screen */
      } finally {
        if (!cancelled) setBooting(false);
      }
    })();

    return () => {
      cancelled = true;
    };
  }, []);

  const handleAuth = ({ token, user: signedInUser }) => {
    setToken(token);
    saveAccount(token, signedInUser);
    setNotice("");
    setAddingAccount(false);
    setUser(signedInUser);
  };

  if (booting) {
    return (
      <div className="boot">
        <Loader2 size={22} className="spin" />
      </div>
    );
  }

  if (!user || addingAccount) {
    return (
      <Auth
        onAuth={handleAuth}
        notice={notice}
        onCancel={
          user
            ? () => {
                setNotice("");
                setAddingAccount(false);
              }
            : undefined
        }
      />
    );
  }

  return (
    <Workspace
      key={user.id}
      user={user}
      onLogout={logout}
      onLogoutAll={logoutAll}
      onSwitch={switchAccount}
      onAddAccount={() => setAddingAccount(true)}
    />
  );
}

export default App;
