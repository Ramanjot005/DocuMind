import { useEffect, useState } from "react";
import { fetchHealthStatus } from "./api/client";

function App() {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const checkBackend = async () => {
    setLoading(true);
    setError("");
    try {
      const data = await fetchHealthStatus();
      setHealth(data);
    } catch (err) {
      setHealth(null);
      setError(err.message || "Unable to reach the backend server.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    checkBackend();
  }, []);

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      {/* Top Navigation */}
      <header className="bg-white border-b border-slate-200">
        <div className="max-w-4xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-white font-bold text-sm">
              DM
            </span>
            <h1 className="text-lg font-semibold text-slate-900">DocuMind</h1>
          </div>
          <span className="text-xs font-medium px-2.5 py-1 rounded-full bg-indigo-50 text-indigo-700">
            Initial Setup
          </span>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-4xl w-full mx-auto px-6 py-10 space-y-6">
        <section className="bg-white rounded-xl border border-slate-200 p-6 shadow-xs">
          <h2 className="text-xl font-semibold text-slate-900">
            RAG-Based Document Q&amp;A Assistant
          </h2>
          <p className="mt-2 text-sm text-slate-600">
            Your React + Vite + Tailwind CSS frontend and FastAPI backend
            skeleton are set up. Use the status panel below to verify both
            services are communicating properly.
          </p>
        </section>

        {/* Backend Connection Status Card */}
        <section className="bg-white rounded-xl border border-slate-200 p-6 shadow-xs">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-semibold text-slate-900">
              Backend Connection Status
            </h3>
            <button
              onClick={checkBackend}
              disabled={loading}
              className="px-3 py-1.5 text-sm font-medium rounded-lg bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-50 cursor-pointer"
            >
              {loading ? "Checking..." : "Recheck"}
            </button>
          </div>

          <div className="mt-4">
            {loading && (
              <p className="text-sm text-slate-500">
                Connecting to FastAPI backend...
              </p>
            )}

            {!loading && error && (
              <div className="rounded-lg bg-rose-50 border border-rose-200 p-4 text-sm text-rose-700">
                <p className="font-medium">Backend not reachable</p>
                <p className="mt-1">{error}</p>
                <p className="mt-2 text-xs text-rose-600">
                  Make sure FastAPI is running on port 8000 before rechecking.
                </p>
              </div>
            )}

            {!loading && health && (
              <div className="rounded-lg bg-emerald-50 border border-emerald-200 p-4 text-sm text-emerald-800 space-y-1">
                <p className="font-medium">Connected to {health.app}</p>
                <p>API Status: {health.status}</p>
                <p>Environment: {health.environment}</p>
                <p>MongoDB: {health.database}</p>
              </div>
            )}
          </div>
        </section>
      </main>
    </div>
  );
}

export default App;
