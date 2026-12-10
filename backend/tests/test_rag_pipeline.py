"""Tests for extraction, chunking, FAISS retrieval, citations, and unanswerable questions."""

from pathlib import Path
import tempfile
import unittest

import docx
import pymupdf

from app.services.document_extractor import ExtractedPage, extract_text_from_file
from app.services.embedding_service import EmbeddingService
from app.services.llm_service import NOT_FOUND_MESSAGE
from app.services.rag_service import RAGService
from app.services.text_chunker import chunk_pages
from app.services.vector_store import FAISSVectorStore


class TestDocumentExtraction(unittest.TestCase):
    """Verify PDF, DOCX, and TXT text extraction and page metadata."""

    def test_extract_pdf_preserves_pages_and_filename(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            pdf_path = Path(tmp_dir) / "sample.pdf"
            doc = pymupdf.open()
            page1 = doc.new_page()
            page1.insert_text((72, 72), "DocuMind uses FastAPI on the backend.")
            page2 = doc.new_page()
            page2.insert_text((72, 72), "FAISS handles vector similarity search.")
            doc.save(pdf_path)
            doc.close()

            pages = extract_text_from_file(pdf_path)

            self.assertEqual(len(pages), 2)
            self.assertEqual(pages[0].filename, "sample.pdf")
            self.assertEqual(pages[0].page_number, 1)
            self.assertIn("FastAPI", pages[0].text)
            self.assertEqual(pages[1].filename, "sample.pdf")
            self.assertEqual(pages[1].page_number, 2)
            self.assertIn("FAISS", pages[1].text)

    def test_extract_docx_preserves_text_and_page_breaks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            docx_path = Path(tmp_dir) / "policy.docx"
            document = docx.Document()
            document.add_paragraph("Remote work is allowed on Fridays.")
            document.add_page_break()
            document.add_paragraph("Annual leave is 20 days per year.")
            document.save(docx_path)

            pages = extract_text_from_file(docx_path)

            self.assertEqual(len(pages), 2)
            self.assertEqual(pages[0].filename, "policy.docx")
            self.assertEqual(pages[0].page_number, 1)
            self.assertIn("Remote work", pages[0].text)
            self.assertEqual(pages[1].filename, "policy.docx")
            self.assertEqual(pages[1].page_number, 2)
            self.assertIn("Annual leave", pages[1].text)

    def test_extract_txt_preserves_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            txt_path = Path(tmp_dir) / "notes.txt"
            txt_path.write_text("Python 3.12 is required for DocuMind.", encoding="utf-8")

            pages = extract_text_from_file(txt_path)

            self.assertEqual(len(pages), 1)
            self.assertEqual(pages[0].filename, "notes.txt")
            self.assertEqual(pages[0].page_number, 1)
            self.assertIn("Python 3.12", pages[0].text)

    def test_unsupported_extension_raises_value_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            csv_path = Path(tmp_dir) / "data.csv"
            csv_path.write_text("col1,col2\n1,2\n", encoding="utf-8")

            with self.assertRaises(ValueError):
                extract_text_from_file(csv_path)


class TestTextChunking(unittest.TestCase):
    """Verify configurable overlapping chunking preserves filename and page number."""

    def test_chunk_pages_overlap_and_metadata(self) -> None:
        pages = [
            ExtractedPage(
                filename="guide.pdf",
                page_number=1,
                text="A" * 40 + " " + "B" * 40 + " " + "C" * 30,
            ),
            ExtractedPage(
                filename="guide.pdf",
                page_number=2,
                text="Second page short text.",
            ),
        ]

        chunks = chunk_pages(pages, chunk_size=50, chunk_overlap=15)

        self.assertGreaterEqual(len(chunks), 4)

        page1_chunks = [c for c in chunks if c.page_number == 1]
        page2_chunks = [c for c in chunks if c.page_number == 2]

        self.assertGreaterEqual(len(page1_chunks), 3)
        self.assertEqual(len(page2_chunks), 1)

        # Consecutive chunks on page 1 must share exact overlap characters.
        self.assertEqual(page1_chunks[0].text[-15:], page1_chunks[1].text[:15])
        self.assertEqual(page1_chunks[1].text[-15:], page1_chunks[2].text[:15])

        for chunk in chunks:
            self.assertEqual(chunk.filename, "guide.pdf")
        self.assertEqual(page2_chunks[0].text, "Second page short text.")


class TestFAISSAndRAGPipeline(unittest.TestCase):
    """Verify real Sentence-Transformers embeddings, FAISS search, citations, and missing answers."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.embedding_service = EmbeddingService()

    def test_faiss_retrieval_and_citation_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            pdf_path = tmp_path / "handbook.pdf"

            doc = pymupdf.open()
            p1 = doc.new_page()
            p1.insert_text(
                (72, 72),
                "DocuMind Backend Architecture: The API server is built with FastAPI and Python.",
            )
            p2 = doc.new_page()
            p2.insert_text(
                (72, 72),
                "Office Cafeteria Menu: Fresh coffee and sandwiches are served from 8 AM to 2 PM.",
            )
            doc.save(pdf_path)
            doc.close()

            vector_store = FAISSVectorStore(faiss_dir=tmp_path / "faiss")
            rag_service = RAGService(
                embedding_service=self.embedding_service,
                vector_store=vector_store,
            )

            upload_result = rag_service.ingest_document(pdf_path, filename="handbook.pdf")
            self.assertEqual(upload_result.pages_extracted, 2)
            self.assertEqual(upload_result.total_indexed_chunks, upload_result.chunks_created)

            # Verify index reloads cleanly from disk.
            reloaded_store = FAISSVectorStore(faiss_dir=tmp_path / "faiss")
            self.assertEqual(reloaded_store.total_chunks, upload_result.chunks_created)

            # Verify retrieval ranks page 1 first and preserves citation metadata.
            matches = rag_service.retrieve_relevant_chunks(
                "Which framework powers the DocuMind API server?",
                top_k=2,
            )
            self.assertGreaterEqual(len(matches), 1)
            self.assertEqual(matches[0]["filename"], "handbook.pdf")
            self.assertEqual(matches[0]["page_number"], 1)
            self.assertIn("FastAPI", matches[0]["text"])

            citations = rag_service._build_citations(matches)
            self.assertEqual(citations[0].filename, "handbook.pdf")
            self.assertEqual(citations[0].page_number, 1)
            self.assertGreater(citations[0].score, 0.25)

    def test_unanswerable_question_returns_not_found(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            txt_path = tmp_path / "handbook.txt"
            txt_path.write_text(
                "Company holiday policy: Employees receive 15 paid vacation days annually.",
                encoding="utf-8",
            )

            vector_store = FAISSVectorStore(faiss_dir=tmp_path / "faiss")
            rag_service = RAGService(
                embedding_service=self.embedding_service,
                vector_store=vector_store,
            )

            # Empty index should return a helpful message without calling the LLM.
            empty_response = rag_service.answer_question("What is the vacation policy?")
            self.assertFalse(empty_response.grounded)
            self.assertEqual(empty_response.sources, [])

            # Index the document, then ask an unrelated question.
            rag_service.ingest_document(txt_path, filename="handbook.txt")
            response = rag_service.answer_question(
                "What is the atmospheric pressure on Neptune?"
            )

            self.assertFalse(response.grounded)
            self.assertEqual(response.sources, [])
            self.assertEqual(response.answer, NOT_FOUND_MESSAGE)


if __name__ == "__main__":
    unittest.main()
