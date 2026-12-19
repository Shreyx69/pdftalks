import { useState } from "react";
import {
  BrainCircuit,
  Plus,
  MessageSquare,
  FileText,
  Settings,
  Search,
  Upload,
  Send,
  Menu,
  X,
  Sparkles,
  Trash2,
  ArrowUpRight,
  Loader2,
} from "lucide-react";

import Markdown from "./Markdown";
import "./App.css";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8001";

function App() {
  const [documents, setDocuments] = useState([]);
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [activeTab, setActiveTab] = useState("dashboard");
  const [mobileMenu, setMobileMenu] = useState(false);
  const [error, setError] = useState("");

  // PDF UPLOAD
  const handleUpload = async (event) => {
    const files = Array.from(event.target.files || []);

    if (!files.length) return;

    setUploading(true);
    setError("");

    try {
      for (const file of files) {
        const formData = new FormData();
        formData.append("file", file);

        const response = await fetch(`${API_URL}/api/upload`, {
          method: "POST",
          body: formData,
        });

        if (!response.ok) {
          throw new Error(`Upload failed for ${file.name}`);
        }

        await response.json();

        setDocuments((previous) => [
          ...previous,
          {
            id: crypto.randomUUID(),
            name: file.name,
            size: file.size,
            status: "Processed",
          },
        ]);
      }
    } catch (err) {
      setError(err.message || "Something went wrong during upload.");
    } finally {
      setUploading(false);
      event.target.value = "";
    }
  };

  // AI CHAT
  const handleSend = async () => {
    if (!question.trim() || loading) return;

    const userQuestion = question.trim();

    setMessages((previous) => [
      ...previous,
      { role: "user", content: userQuestion },
    ]);

    setQuestion("");
    setLoading(true);
    setError("");

    try {
      const response = await fetch(`${API_URL}/api/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: userQuestion,
        }),
      });

      if (!response.ok) {
        throw new Error("Failed to get AI response.");
      }

      const data = await response.json();

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: data.answer || "No answer received.",
          sources: data.sources || [],
        },
      ]);
    } catch (err) {
      setError(err.message || "Unable to connect to the backend.");

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: "Something went wrong. Please try again.",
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

  // DELETE DOCUMENT
  const deleteDocument = (id) => {
    setDocuments((previous) =>
      previous.filter((doc) => doc.id !== id)
    );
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
            className="menu-item"
            onClick={() => setActiveTab("settings")}
          >
            <Settings size={18} />
            Settings
          </button>
        </div>

        <div className="sidebar-bottom">
          <div className="sidebar-status">
            <span className="status-dot"></span>
            AI Engine Connected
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
              <span className="status-dot"></span>
              AI Online
            </div>

            <div className="profile">S</div>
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
                  <p>Conversations</p>
                  <h2>{messages.length > 0 ? 1 : 0}</h2>
                  <span>Current session</span>
                </div>
              </div>

              <div className="stat-card">
                <div className="stat-icon green">
                  <BrainCircuit size={21} />
                </div>

                <div>
                  <p>AI Status</p>
                  <h2>Online</h2>
                  <span>RAG engine ready</span>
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

                <small>PDF FILES ONLY</small>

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

              {documents.length === 0 ? (
                <p className="empty-documents">
                  No documents uploaded yet.
                </p>
              ) : (
                documents.map((doc) => (
                  <div className="document-row" key={doc.id}>
                    <FileText size={20} />

                    <div>
                      <h4>{doc.name}</h4>
                      <span>
                        {(doc.size / 1024 / 1024).toFixed(2)} MB
                      </span>
                    </div>

                    <span className="document-status">
                      {doc.status}
                    </span>

                    <button onClick={() => deleteDocument(doc.id)}>
                      <Trash2 size={17} />
                    </button>
                  </div>
                ))
              )}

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
                        {[
                          ...new Set(
                            message.sources.map((source) =>
                              source.split("/").pop()
                            )
                          ),
                        ].map((name) => (
                          <p key={name}>
                            <FileText size={13} />
                            {name}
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

            </div>

            <div className="chat-input-area">

              <textarea
                placeholder="Ask anything about your PDF..."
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
                  Powered by AI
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

            {documents.length === 0 ? (
              <p className="empty-documents">
                No documents available.
              </p>
            ) : (
              documents.map((doc) => (
                <div className="document-row" key={doc.id}>
                  <FileText size={20} />
                  <h4>{doc.name}</h4>
                  <button onClick={() => deleteDocument(doc.id)}>
                    <Trash2 size={17} />
                  </button>
                </div>
              ))
            )}
          </section>
        )}

        {/* SETTINGS */}

        {activeTab === "settings" && (
          <section className="dashboard">
            <h1>Settings</h1>
            <p>PdfTalks application settings.</p>

            <div className="settings-card">
              <h3>AI Engine</h3>
              <p>Groq + LangChain + RAG</p>
              <span className="status-dot"></span>
              Connected
            </div>
          </section>
        )}

      </main>

    </div>
  );
}

export default App;