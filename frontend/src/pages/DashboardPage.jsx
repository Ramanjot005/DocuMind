import { Link } from "react-router-dom";
import DocumentListCard from "../components/DocumentListCard";
import DocumentUploadCard from "../components/DocumentUploadCard";
import SidebarLayout from "../components/SidebarLayout";
import { useAuth } from "../context/AuthContext";
import { useDocuments } from "../hooks/useDocuments";

export default function DashboardPage() {
  const { user } = useAuth();
  const {
    documents,
    totalIndexedChunks,
    loading,
    uploading,
    deletingId,
    error,
    successMessage,
    refreshDocuments,
    handleUpload,
    handleDelete,
    clearMessages,
  } = useDocuments();

  const totalPages = documents.reduce((sum, doc) => sum + (doc.num_pages || 0), 0);

  return (
    <SidebarLayout
      title="Dashboard"
      subtitle="Overview of your private knowledge base"
    >
      <div className="space-y-6">
        {/* Welcome Banner */}
        <section className="bg-white border border-slate-200 rounded-2xl shadow-xs p-6 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <h2 className="text-xl font-bold text-slate-900">
              Welcome back, {user?.name || "there"}
            </h2>
            <p className="text-sm text-slate-600 mt-1">
              Upload PDF, DOCX, or TXT files and ask questions with page-level source citations. Your files and search index are isolated to your account.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3 shrink-0">
            <Link
              to="/documents"
              className="px-4 py-2 rounded-xl border border-slate-200 bg-white text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Manage Documents
            </Link>
            <Link
              to="/chat"
              className="px-4 py-2 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 text-white text-sm font-semibold shadow-xs hover:from-blue-700 hover:to-indigo-700"
            >
              Ask AI Assistant
            </Link>
          </div>
        </section>

        {/* Stats Row */}
        <section className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="bg-white border border-slate-200 rounded-2xl shadow-xs p-5">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Uploaded Documents
            </p>
            <p className="mt-2 text-2xl font-bold text-slate-900">
              {documents.length}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Private to {user?.email}
            </p>
          </div>

          <div className="bg-white border border-slate-200 rounded-2xl shadow-xs p-5">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Total Pages Parsed
            </p>
            <p className="mt-2 text-2xl font-bold text-slate-900">{totalPages}</p>
            <p className="mt-1 text-xs text-slate-500">
              Preserved for page citations
            </p>
          </div>

          <div className="bg-white border border-slate-200 rounded-2xl shadow-xs p-5">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Indexed Chunks
            </p>
            <p className="mt-2 text-2xl font-bold text-indigo-600">
              {totalIndexedChunks}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Stored in your isolated FAISS index
            </p>
          </div>
        </section>

        {/* Quick Upload & Document List */}
        <DocumentUploadCard
          uploading={uploading}
          error={error}
          successMessage={successMessage}
          onUpload={handleUpload}
          onClearMessages={clearMessages}
        />

        <DocumentListCard
          documents={documents}
          totalIndexedChunks={totalIndexedChunks}
          loading={loading}
          deletingId={deletingId}
          onDelete={handleDelete}
          onRefresh={refreshDocuments}
        />
      </div>
    </SidebarLayout>
  );
}
