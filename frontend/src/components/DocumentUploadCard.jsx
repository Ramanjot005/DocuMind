import { useRef, useState } from "react";

export default function DocumentUploadCard({
  uploading,
  error,
  successMessage,
  onUpload,
  onClearMessages,
}) {
  const fileInputRef = useRef(null);
  const [selectedFile, setSelectedFile] = useState(null);
  const [dragActive, setDragActive] = useState(false);

  const handleFileChange = (event) => {
    const file = event.target.files?.[0] || null;
    setSelectedFile(file);
    onClearMessages?.();
  };

  const handleDrop = (event) => {
    event.preventDefault();
    setDragActive(false);
    const file = event.dataTransfer.files?.[0] || null;
    if (file) {
      setSelectedFile(file);
      onClearMessages?.();
    }
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (!selectedFile || uploading) {
      return;
    }

    const result = await onUpload(selectedFile);
    if (result) {
      setSelectedFile(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  };

  return (
    <section className="bg-white border border-slate-200 rounded-2xl shadow-xs p-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            Upload Document
          </h2>
          <p className="text-sm text-slate-500 mt-0.5">
            Supported formats: PDF, DOCX, and TXT. Files are extracted, chunked, and indexed privately for your account.
          </p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="mt-5 space-y-4">
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={handleDrop}
          className={`border-2 border-dashed rounded-xl p-6 text-center transition-colors ${
            dragActive
              ? "border-indigo-500 bg-indigo-50/50"
              : "border-slate-200 bg-slate-50/70 hover:border-indigo-300"
          }`}
        >
          <input
            ref={fileInputRef}
            id="document-upload-input"
            type="file"
            accept=".pdf,.docx,.txt"
            onChange={handleFileChange}
            className="sr-only"
          />

          <div className="mx-auto h-10 w-10 rounded-full bg-indigo-50 text-indigo-600 flex items-center justify-center mb-3">
            <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
            </svg>
          </div>

          <label
            htmlFor="document-upload-input"
            className="text-sm font-medium text-indigo-600 hover:text-indigo-700 cursor-pointer"
          >
            Choose a file
          </label>
          <span className="text-sm text-slate-500"> or drag and drop it here</span>

          {selectedFile ? (
            <p className="mt-2 text-xs font-medium text-slate-700">
              Selected: {selectedFile.name} ({Math.max(1, Math.round(selectedFile.size / 1024))} KB)
            </p>
          ) : (
            <p className="mt-1 text-xs text-slate-400">PDF, DOCX, or TXT</p>
          )}
        </div>

        {uploading && (
          <div className="rounded-xl bg-indigo-50 border border-indigo-100 p-3.5 flex items-center gap-3 text-sm text-indigo-800">
            <span className="h-4 w-4 rounded-full border-2 border-indigo-600 border-t-transparent animate-spin shrink-0" />
            <span>Uploading, extracting pages, and generating FAISS embeddings...</span>
          </div>
        )}

        {error && (
          <div
            role="alert"
            className="rounded-xl bg-rose-50 border border-rose-200 p-3.5 text-sm text-rose-700"
          >
            {error}
          </div>
        )}

        {successMessage && (
          <div
            role="status"
            className="rounded-xl bg-emerald-50 border border-emerald-200 p-3.5 text-sm text-emerald-800"
          >
            {successMessage}
          </div>
        )}

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={!selectedFile || uploading}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 text-white text-sm font-semibold shadow-xs hover:from-blue-700 hover:to-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer transition-all"
          >
            {uploading ? "Uploading & Indexing..." : "Upload & Index Document"}
          </button>
        </div>
      </form>
    </section>
  );
}
