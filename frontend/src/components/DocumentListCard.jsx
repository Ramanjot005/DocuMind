function formatDate(dateString) {
  if (!dateString) return "—";
  const date = new Date(dateString);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

const FILE_BADGE_STYLES = {
  pdf: "bg-rose-50 text-rose-700 border-rose-200",
  docx: "bg-blue-50 text-blue-700 border-blue-200",
  txt: "bg-slate-100 text-slate-700 border-slate-200",
};

export default function DocumentListCard({
  documents,
  totalIndexedChunks,
  loading,
  deletingId,
  onDelete,
  onRefresh,
}) {
  return (
    <section className="bg-white border border-slate-200 rounded-2xl shadow-xs overflow-hidden">
      <div className="px-6 py-4 border-b border-slate-200 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            Your Uploaded Documents
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            {documents.length} document{documents.length === 1 ? "" : "s"} ·{" "}
            {totalIndexedChunks} indexed vector chunk{totalIndexedChunks === 1 ? "" : "s"}
          </p>
        </div>

        {onRefresh && (
          <button
            type="button"
            onClick={onRefresh}
            disabled={loading}
            className="px-3.5 py-1.5 rounded-lg border border-slate-200 bg-white text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50 cursor-pointer"
          >
            {loading ? "Refreshing..." : "Refresh"}
          </button>
        )}
      </div>

      {loading && documents.length === 0 ? (
        <div className="p-8 text-center text-sm text-slate-500">
          Loading your documents...
        </div>
      ) : documents.length === 0 ? (
        <div className="p-10 text-center">
          <p className="text-sm font-medium text-slate-700">
            No documents uploaded yet
          </p>
          <p className="text-xs text-slate-500 mt-1">
            Upload a PDF, DOCX, or TXT file above to start asking questions.
          </p>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-xs font-semibold text-slate-500 uppercase tracking-wider">
                <th className="py-3 px-6">Filename</th>
                <th className="py-3 px-4">Type</th>
                <th className="py-3 px-4">Pages</th>
                <th className="py-3 px-4">Chunks</th>
                <th className="py-3 px-4">Uploaded</th>
                <th className="py-3 px-6 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 text-sm">
              {documents.map((doc) => {
                const fileType = (doc.file_type || "").toLowerCase();
                const badgeClass =
                  FILE_BADGE_STYLES[fileType] ||
                  "bg-slate-100 text-slate-700 border-slate-200";
                const isDeleting = deletingId === doc.document_id;

                return (
                  <tr key={doc.document_id} className="hover:bg-slate-50/70">
                    <td className="py-3.5 px-6 font-medium text-slate-900">
                      {doc.filename}
                    </td>
                    <td className="py-3.5 px-4">
                      <span
                        className={`inline-flex px-2 py-0.5 text-xs font-semibold uppercase rounded-md border ${badgeClass}`}
                      >
                        {fileType || "file"}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 text-slate-600">{doc.num_pages}</td>
                    <td className="py-3.5 px-4 text-slate-600">{doc.num_chunks}</td>
                    <td className="py-3.5 px-4 text-slate-500 whitespace-nowrap">
                      {formatDate(doc.uploaded_at)}
                    </td>
                    <td className="py-3.5 px-6 text-right">
                      <button
                        type="button"
                        onClick={() => onDelete(doc.document_id)}
                        disabled={isDeleting}
                        aria-label={`Delete ${doc.filename}`}
                        className="px-3 py-1.5 rounded-lg border border-rose-200 bg-rose-50 text-xs font-medium text-rose-700 hover:bg-rose-100 disabled:opacity-50 cursor-pointer transition-colors"
                      >
                        {isDeleting ? "Deleting..." : "Delete"}
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
