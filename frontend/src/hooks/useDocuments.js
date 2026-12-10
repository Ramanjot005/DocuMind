import { useCallback, useEffect, useState } from "react";
import {
  deleteDocument as deleteDocumentApi,
  fetchDocuments as fetchDocumentsApi,
  uploadDocument as uploadDocumentApi,
} from "../api/client";

const ALLOWED_EXTENSIONS = [".pdf", ".docx", ".txt"];

export function useDocuments({ autoFetch = true } = {}) {
  const [documents, setDocuments] = useState([]);
  const [totalIndexedChunks, setTotalIndexedChunks] = useState(0);
  const [loading, setLoading] = useState(autoFetch);
  const [uploading, setUploading] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");

  const refreshDocuments = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await fetchDocumentsApi();
      setDocuments(Array.isArray(data?.documents) ? data.documents : []);
      setTotalIndexedChunks(Number(data?.total_indexed_chunks ?? 0));
    } catch (err) {
      setError(err.message || "Failed to load your documents.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (autoFetch) {
      refreshDocuments();
    }
  }, [autoFetch, refreshDocuments]);

  const handleUpload = useCallback(
    async (file) => {
      setError("");
      setSuccessMessage("");

      if (!file) {
        setError("Please choose a PDF, DOCX, or TXT file to upload.");
        return null;
      }

      const lowerName = file.name.toLowerCase();
      const hasValidExt = ALLOWED_EXTENSIONS.some((ext) => lowerName.endsWith(ext));
      if (!hasValidExt) {
        setError("Unsupported file type. Please upload a .pdf, .docx, or .txt file.");
        return null;
      }

      setUploading(true);
      try {
        const result = await uploadDocumentApi(file);
        setSuccessMessage(
          `"${result.filename}" indexed (${result.pages_extracted} page${
            result.pages_extracted === 1 ? "" : "s"
          }, ${result.chunks_created} chunk${result.chunks_created === 1 ? "" : "s"}).`
        );
        await refreshDocuments();
        return result;
      } catch (err) {
        setError(err.message || "Failed to upload document.");
        return null;
      } finally {
        setUploading(false);
      }
    },
    [refreshDocuments]
  );

  const handleDelete = useCallback(
    async (documentId) => {
      setError("");
      setSuccessMessage("");
      setDeletingId(documentId);

      try {
        const result = await deleteDocumentApi(documentId);
        setDocuments((prev) => prev.filter((doc) => doc.document_id !== documentId));
        setTotalIndexedChunks(Number(result?.remaining_indexed_chunks ?? 0));
        setSuccessMessage(result?.message || "Document deleted successfully.");
        return result;
      } catch (err) {
        setError(err.message || "Failed to delete document.");
        return null;
      } finally {
        setDeletingId(null);
      }
    },
    []
  );

  const clearMessages = useCallback(() => {
    setError("");
    setSuccessMessage("");
  }, []);

  return {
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
  };
}
