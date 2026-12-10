import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { askQuestion } from "../api/client";
import ChatMessage from "../components/ChatMessage";
import SidebarLayout from "../components/SidebarLayout";
import { useAuth } from "../context/AuthContext";
import { useDocuments } from "../hooks/useDocuments";

const SUGGESTED_QUESTIONS = [
  "Summarize the key points from my uploaded documents.",
  "What policies or deadlines are mentioned in my files?",
  "What technologies or requirements are described?",
];

export default function ChatPage() {
  const { user } = useAuth();
  const { documents, totalIndexedChunks, loading: docsLoading } = useDocuments();

  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState("");
  const bottomRef = useRef(null);

  // Reset conversation history if the logged-in user changes.
  useEffect(() => {
    setMessages([]);
    setError("");
  }, [user?.id]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, asking]);

  const submitQuestion = async (text) => {
    const trimmed = text.trim();
    if (!trimmed || asking) {
      return;
    }

    setError("");
    const userMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      content: trimmed,
    };
    setMessages((prev) => [...prev, userMessage]);
    setQuestion("");
    setAsking(true);

    try {
      const response = await askQuestion({ question: trimmed });
      const assistantMessage = {
        id: `assistant-${Date.now()}`,
        role: "assistant",
        content: response.answer,
        sources: response.sources || [],
        grounded: response.grounded,
      };
      setMessages((prev) => [...prev, assistantMessage]);
    } catch (err) {
      setError(err.message || "Unable to get an answer from the AI assistant.");
    } finally {
      setAsking(false);
    }
  };

  const handleFormSubmit = (event) => {
    event.preventDefault();
    submitQuestion(question);
  };

  return (
    <SidebarLayout
      title="AI Document Chat"
      subtitle="Ask questions grounded strictly in your uploaded files"
    >
      <div className="flex flex-col h-[calc(100vh-10rem)] min-h-[480px] bg-white border border-slate-200 rounded-2xl shadow-xs overflow-hidden">
        {/* Top Context Bar */}
        <div className="px-5 py-3.5 border-b border-slate-200 bg-slate-50/70 flex flex-wrap items-center justify-between gap-2">
          <div className="text-xs text-slate-600">
            {docsLoading ? (
              <span>Checking your indexed documents...</span>
            ) : (
              <span>
                Searching across{" "}
                <strong className="text-slate-900">{documents.length}</strong>{" "}
                document{documents.length === 1 ? "" : "s"} (
                <strong className="text-indigo-700">{totalIndexedChunks}</strong>{" "}
                chunks)
              </span>
            )}
          </div>

          <div className="flex items-center gap-3">
            {messages.length > 0 && (
              <button
                type="button"
                onClick={() => {
                  setMessages([]);
                  setError("");
                }}
                className="text-xs font-medium text-slate-500 hover:text-slate-800 cursor-pointer"
              >
                Clear chat
              </button>
            )}
            <Link
              to="/documents"
              className="text-xs font-semibold text-indigo-600 hover:text-indigo-700"
            >
              Upload more files →
            </Link>
          </div>
        </div>

        {/* Message List */}
        <div className="flex-1 overflow-y-auto p-5 space-y-5 bg-slate-50/40">
          {!docsLoading && documents.length === 0 && (
            <div className="rounded-2xl bg-white border border-slate-200 p-6 text-center max-w-lg mx-auto my-6 shadow-xs">
              <p className="text-sm font-semibold text-slate-900">
                No documents indexed yet
              </p>
              <p className="text-xs text-slate-500 mt-1">
                Upload at least one PDF, DOCX, or TXT document first so DocuMind can search it and cite page numbers.
              </p>
              <Link
                to="/documents"
                className="inline-flex mt-4 px-4 py-2 rounded-xl bg-indigo-600 text-white text-xs font-semibold hover:bg-indigo-700"
              >
                Go to Documents
              </Link>
            </div>
          )}

          {messages.length === 0 && documents.length > 0 && (
            <div className="max-w-2xl mx-auto py-8 text-center space-y-4">
              <h2 className="text-base font-semibold text-slate-900">
                Ask anything about your documents
              </h2>
              <p className="text-xs text-slate-500">
                Answers include source citations with filename and page number. If a topic isn&apos;t in your files, DocuMind will tell you instead of guessing.
              </p>
              <div className="flex flex-wrap justify-center gap-2 pt-2">
                {SUGGESTED_QUESTIONS.map((sample) => (
                  <button
                    key={sample}
                    type="button"
                    onClick={() => submitQuestion(sample)}
                    className="px-3.5 py-2 rounded-xl bg-white border border-slate-200 text-xs font-medium text-slate-700 hover:border-indigo-300 hover:text-indigo-700 shadow-2xs cursor-pointer transition-colors"
                  >
                    {sample}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg) => (
            <ChatMessage key={msg.id} message={msg} />
          ))}

          {asking && (
            <div className="flex justify-start">
              <div className="bg-white border border-slate-200 rounded-2xl px-4 py-3 text-sm text-slate-600 flex items-center gap-3 shadow-xs">
                <span className="h-4 w-4 rounded-full border-2 border-indigo-600 border-t-transparent animate-spin" />
                <span>Searching documents and generating answer...</span>
              </div>
            </div>
          )}

          <div ref={bottomRef} />
        </div>

        {/* Error Banner */}
        {error && (
          <div
            role="alert"
            className="mx-5 mb-3 rounded-xl bg-rose-50 border border-rose-200 px-4 py-2.5 text-sm text-rose-700"
          >
            {error}
          </div>
        )}

        {/* Input Form */}
        <form
          onSubmit={handleFormSubmit}
          className="p-4 border-t border-slate-200 bg-white flex items-center gap-3"
        >
          <label htmlFor="chat-question-input" className="sr-only">
            Ask a question about your documents
          </label>
          <input
            id="chat-question-input"
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask a question about your uploaded documents..."
            disabled={asking}
            className="flex-1 rounded-xl border border-slate-200 bg-slate-50/60 px-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/30 focus:border-indigo-500 disabled:opacity-60"
          />
          <button
            type="submit"
            disabled={!question.trim() || asking}
            className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 text-white text-sm font-semibold shadow-xs hover:from-blue-700 hover:to-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer transition-all"
          >
            {asking ? "Sending..." : "Ask"}
          </button>
        </form>
      </div>
    </SidebarLayout>
  );
}
