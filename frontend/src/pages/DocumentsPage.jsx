import DocumentListCard from "../components/DocumentListCard";
import DocumentUploadCard from "../components/DocumentUploadCard";
import SidebarLayout from "../components/SidebarLayout";
import { useDocuments } from "../hooks/useDocuments";

export default function DocumentsPage() {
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

  return (
    <SidebarLayout
      title="Documents"
      subtitle="Upload, inspect, and remove your indexed files"
    >
      <div className="space-y-6">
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
