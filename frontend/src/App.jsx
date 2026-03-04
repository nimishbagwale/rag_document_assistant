import React, { useState, useRef, useEffect } from 'react';
import './App.css';

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [sessions, setSessions] = useState([]);
  const [currentSessionId, setCurrentSessionId] = useState(null);
  const [sessionFiles, setSessionFiles] = useState({});
  const [isUploading, setIsUploading] = useState(false);
  const fileInputRef = useRef(null);
  const messagesEndRef = useRef(null);
  const [openMenu, setOpenMenu] = useState(null);
  const [renamingSessionId, setRenamingSessionId] = useState(null);
  const [renameValue, setRenameValue] = useState("");
  const [isThinking, setIsThinking] = useState(false);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!input.trim() || !currentSessionId) return;

    const questionText = input.trim();

    const userMessage = {
      id: `user-${Date.now()}`,
      type: "user",
      content: questionText,
    };

    setMessages(prev => [...prev, userMessage]);
    setInput("");
    setIsThinking(true);

    const thinkingId = `thinking-${Date.now()}`;

    // 🔥 Add temporary thinking message
    setMessages(prev => [
      ...prev,
      {
        id: thinkingId,
        type: "assistant",
        content: "Thinking...",
        isTemporary: true
      }
    ]);

    try {
      const response = await fetch(
        `http://localhost:8000/ask/${currentSessionId}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ question: questionText })
        }
      );

      const data = await response.json();

      // 🔥 Replace thinking message with real answer
      setMessages(prev =>
        prev.map(msg =>
          msg.id === thinkingId
            ? {
                id: `assistant-${Date.now()}`,
                type: "assistant",
                content: data.answer
              }
            : msg
        )
      );

    } catch (error) {
      console.error("Chat error:", error);
    }

    setIsThinking(false);
  };

  const handleFileUpload = async (e) => {
    const files = Array.from(e.target.files);
    if (!files.length || !currentSessionId) return;

    setIsUploading(true);

    try {
      for (let file of files) {
        const formData = new FormData();
        formData.append("file", file);

        await fetch(
          `http://localhost:8000/upload_files/${currentSessionId}`,
          {
            method: 'POST',
            body: formData
          }
        );
      }

      const newFiles = files.map(file => ({
        id: Date.now() + Math.random(),
        name: file.name,
        size: (file.size / 1024).toFixed(2) + ' KB',
        uploadedAt: new Date().toLocaleString()
      }));

      setSessionFiles(prev => ({
      ...prev,
      [currentSessionId]: [
        ...(prev[currentSessionId] || []),
        ...newFiles
      ]
    }));

    } catch (error) {
      console.error("Upload error:", error);
    }

    setIsUploading(false);
    fileInputRef.current.value = "";
  };

  const handleNewSession = async () => {
  try {
    const response = await fetch('http://localhost:8000/create_session', {
      method: 'POST'
    });

    const data = await response.json();

    const newSession = {
      id: data.session_id,   // 🔥 real backend ID
      name: data.session_id,
      date: new Date().toLocaleDateString(),
      preview: 'Start chatting...'
    };

    setSessions(prev => [newSession, ...prev]);
    setCurrentSessionId(data.session_id);
    setMessages([]);

  } catch (error) {
    console.error("Session creation error:", error);
  }
};

  const loadSession = async (sessionId) => {
    setCurrentSessionId(sessionId);

    try {
      const response = await fetch(
        `http://localhost:8000/history/${sessionId}`
      );

      const data = await response.json();
      const historyData = data.history || [];

      if (Array.isArray(historyData)) {

        const formattedMessages = [];

        historyData.forEach((item, index) => {

          // Convert backend format → frontend format

          if (item.role && item.content) {
            formattedMessages.push({
              id: Date.now() + index,
              type: item.role === "user" ? "user" : "assistant",
              content: item.content,
              timestamp: ""
            });
          }
        });

        setMessages(formattedMessages);
      }

      const filesResponse = await fetch(
        `http://localhost:8000/files/${sessionId}`
      );

      if (!filesResponse.ok) {
        throw new Error("Failed to load files");
      }

      const filesData = await filesResponse.json();

      const formattedFiles = filesData.files.map(name => ({
        id: `${name}-${Date.now()}`,
        name,
        size: '',
        uploadedAt: ''
      }));

      setSessionFiles(prev => ({
        ...prev,
        [sessionId]: formattedFiles
      }));

    } catch (error) {
      console.error("History load error:", error);
    }
  };

  const removeFile = async (file) => {
    if (!currentSessionId) return;

    try {
      await fetch(
        `http://localhost:8000/delete_file/${currentSessionId}/${encodeURIComponent(file.name)}`,
        { method: 'DELETE' }
      );

      setSessionFiles(prev => ({
        ...prev,
        [currentSessionId]: prev[currentSessionId].filter(
          f => f.id !== file.id
        )
      }));

    } catch (error) {
      console.error("Delete error:", error);
    }
  };

  const handleDelete = async (sessionId) => {
    const confirmDelete = window.confirm("Delete this session permanently?");
    if (!confirmDelete) return;

    try {
      await fetch(`http://localhost:8000/delete_session/${sessionId}`, {
        method: "DELETE",
      });

      if (currentSessionId === sessionId) {
        setCurrentSessionId(null);
        setMessages([]);
      }

      await fetchSessions();
      setOpenMenu(null);

    } catch (error) {
      console.error("Delete session error:", error);
    }
  };

  const handleRename = async (sessionId) => {
    if (!renameValue.trim()) return;

    try {
      const response = await fetch(
        `http://localhost:8000/rename_session/${sessionId}`,
        {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ new_name: renameValue.trim() }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        alert(data.detail);
        return;
      }

      const newId = data.new_session_id;

      setSessionFiles(prev => {
        const updated = { ...prev };
        if (updated[sessionId]) {
          updated[newId] = updated[sessionId];
          delete updated[sessionId];
        }
        return updated;
      });

      setCurrentSessionId(newId);
      setRenamingSessionId(null);
      setRenameValue("");

      await fetchSessions();

    } catch (error) {
      console.error("Rename error:", error);
    }
  };

  const fetchSessions = async () => {
    try {
      const response = await fetch('http://localhost:8000/list_sessions');
      const data = await response.json();

      const formatted = data.sessions.map(id => ({
        id: id,
        name: id,
        date: '',
        preview: ''
      }));

      setSessions(formatted);

    } catch (error) {
      console.error("Session list error:", error);
    }
  };

  useEffect(() => {
    fetchSessions();
  }, []);

  return (
    <div className={`app-container ${!currentSessionId ? 'welcome-mode' : ''}`}>
      {/* Sidebar - Past Sessions */}
      <div className="sidebar">
        <div className="sidebar-header">
          <h2>Sessions</h2>
            <button className="new-session-btn" onClick={handleNewSession}>
              +{/* This is the actual plus sign */}
            </button>
        </div>
        <div className="sessions-list">
          {sessions.map((session) => (
            <div
              key={session.id}
              className={`session-item ${currentSessionId === session.id ? "active" : ""}`}
            >
              <div
                className="session-info"
                onClick={() => loadSession(session.id)}
              >
              {renamingSessionId === session.id ? (
                <input
                  className="rename-input"
                  value={renameValue}
                  autoFocus
                  onChange={(e) => setRenameValue(e.target.value)}
                  onBlur={() => setRenamingSessionId(null)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      handleRename(session.id);
                    }
                  }}
                />
              ) : (
                <div className="session-name">{session.name}</div>
              )}
              </div>

              <div className="session-menu-wrapper">
                <button
                  className="session-menu-btn"
                  onClick={(e) => {
                    e.stopPropagation();
                    setOpenMenu(openMenu === session.id ? null : session.id);
                  }}
                >
                  ⋮
                </button>

                {openMenu === session.id && (
                  <div className="session-dropdown">
                    <div
                      className="dropdown-item"
                      onClick={() => {
                        setRenamingSessionId(session.id);
                        setRenameValue(session.name.replace("session_", ""));
                        setOpenMenu(null);
                      }}
                    >
                      Rename
                    </div>
                    <div
                      className="dropdown-item delete"
                      onClick={() => handleDelete(session.id)}
                    >
                      Delete
                    </div>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Main Section */}
      <div className="main-content">

        {!currentSessionId ? (
          <div className="welcome-screen">
            <h1>RAG Document Assistant</h1>

            <form className="welcome-input-container" onSubmit={handleNewSession}>
              <input
                type="text"
                placeholder="Ask anything about your documents..."
                className="welcome-input"
                value={input}
                onChange={(e) => setInput(e.target.value)}
              />
              <button
                type="submit"
                className="welcome-send-btn"
                disabled={!input.trim()}
                onClick={async (e) => {
                  e.preventDefault();
                  const firstQuestion = input.trim();
                  if (!firstQuestion) return;

                  await handleNewSession();

                  setTimeout(() => {
                    setInput(firstQuestion);
                    handleSendMessage(new Event("submit"));
                  }, 300);
                }}
              >
                Start
              </button>
            </form>

            <button
              className="welcome-upload-btn"
              onClick={() => {
                handleNewSession().then(() => {
                  setTimeout(() => fileInputRef.current?.click(), 300);
                });
              }}
            >
              Upload PDFs
            </button>
          </div>
        ) : (
          <>
            <div className="chat-header">
              <h1>RAG Document Assistant</h1>
              <p>Ask questions about your uploaded documents</p>
            </div>

            <div className="chat-messages">
              {messages.map(message => (
                <div
                  key={message.id}
                  className={`message ${message.type} ${message.isTemporary ? "thinking" : ""}`}
                >
                  <div className="message-avatar">
                    {message.type === 'user' ? 'U' : 'AI'}
                  </div>
                  <div className="message-content">
                    <p>{message.content}</p>
                  </div>
                </div>
              ))}
              <div ref={messagesEndRef} />
            </div>

            <form className="chat-input-container" onSubmit={handleSendMessage}>
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask a question..."
                className="chat-input"
              />
              <button type="submit" className="send-btn" disabled={!input.trim()}>
                →
              </button>
            </form>
          </>
        )}

      </div>

      {/* Right Panel - Document Upload */}
      {currentSessionId && (
        <div className="upload-panel">
          <div className="upload-header">
            <h2>Documents</h2>
          </div>

          <div className="upload-section">
            <input
              type="file"
              ref={fileInputRef}
              onChange={handleFileUpload}
              accept=".pdf"
              multiple
              style={{ display: 'none' }}
            />
            <button
              className="upload-btn"
              onClick={() => fileInputRef.current?.click()}
              disabled={isUploading}
            >
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                <polyline points="17 8 12 3 7 8"></polyline>
                <line x1="12" y1="3" x2="12" y2="15"></line>
              </svg>
              {isUploading ? 'Uploading...' : 'Upload PDFs'}
            </button>
          </div>

          <div className="files-list">
            {!(sessionFiles[currentSessionId]?.length) ? (
              <div className="no-files">
                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                  <path d="M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"></path>
                  <polyline points="13 2 13 9 20 9"></polyline>
                </svg>
                <p>No documents uploaded</p>
              </div>
            ) : (
              sessionFiles[currentSessionId]?.map(file => (
                <div key={file.id} className="file-item">
                  <div className="file-icon">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <path d="M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"></path>
                      <polyline points="13 2 13 9 20 9"></polyline>
                    </svg>
                  </div>
                  <div className="file-info">
                    <div className="file-name">{file.name}</div>
                    <div className="file-meta">{file.size}</div>
                  </div>
                  <button className="remove-file-btn" onClick={() => removeFile(file)}>
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <line x1="18" y1="6" x2="6" y2="18"></line>
                      <line x1="6" y1="6" x2="18" y2="18"></line>
                    </svg>
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
