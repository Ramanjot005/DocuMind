"""Tests for JWT authentication, MongoDB persistence, and per-user FAISS isolation."""

from datetime import datetime, timedelta, timezone
import io
from pathlib import Path
import secrets
import tempfile
import unittest
import uuid

from bson import ObjectId
import docx
from fastapi.testclient import TestClient
import jwt
import pymupdf
from pymongo import MongoClient

from app.core.config import settings
from app.db.mongodb import get_database
from app.main import app
from app.services.embedding_service import EmbeddingService
from app.services.rag_service import RAGService, get_rag_service


class TestAuthAndUserIsolation(unittest.TestCase):
    """End-to-end tests for auth, ownership, cross-user isolation, and deletion."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp_dir = tempfile.TemporaryDirectory()
        cls.tmp_path = Path(cls.tmp_dir.name)
        cls.test_db_name = f"documind_test_{uuid.uuid4().hex[:12]}"

        cls._orig_jwt_secret = settings.JWT_SECRET_KEY
        cls._orig_upload_dir = settings.UPLOAD_DIR
        cls._orig_faiss_dir = settings.FAISS_DIR

        settings.JWT_SECRET_KEY = secrets.token_hex(32)
        settings.UPLOAD_DIR = str(cls.tmp_path / "uploads")
        settings.FAISS_DIR = str(cls.tmp_path / "faiss_indexes")

        cls.mongo_client = MongoClient(settings.MONGODB_URI, serverSelectionTimeoutMS=2000)
        cls.test_db = cls.mongo_client[cls.test_db_name]
        cls.embedding_service = EmbeddingService()
        cls.rag_service = RAGService(
            embedding_service=cls.embedding_service,
            faiss_base_dir=cls.tmp_path / "faiss_indexes",
        )

        app.dependency_overrides[get_database] = lambda: cls.test_db
        app.dependency_overrides[get_rag_service] = lambda: cls.rag_service
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls) -> None:
        app.dependency_overrides.clear()
        cls.mongo_client.drop_database(cls.test_db_name)
        cls.mongo_client.close()
        settings.JWT_SECRET_KEY = cls._orig_jwt_secret
        settings.UPLOAD_DIR = cls._orig_upload_dir
        settings.FAISS_DIR = cls._orig_faiss_dir
        cls.tmp_dir.cleanup()

    def setUp(self) -> None:
        self.test_db["users"].delete_many({})
        self.test_db["documents"].delete_many({})

    def _register_user(self, name: str, email: str, password: str) -> dict:
        response = self.client.post(
            "/api/auth/register",
            json={"name": name, "email": email, "password": password},
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    @staticmethod
    def _auth_headers(token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    def test_register_and_login_flow(self) -> None:
        reg_data = self._register_user("Alice", "Alice@Example.com", "StrongPass123!")
        self.assertIn("access_token", reg_data)
        self.assertEqual(reg_data["token_type"], "bearer")
        self.assertEqual(reg_data["user"]["email"], "alice@example.com")

        # Verify password is stored hashed in MongoDB (never plain text).
        stored_user = self.test_db["users"].find_one({"email": "alice@example.com"})
        self.assertIsNotNone(stored_user)
        self.assertNotEqual(stored_user["hashed_password"], "StrongPass123!")
        self.assertTrue(stored_user["hashed_password"].startswith("$2"))

        # Duplicate registration must return 409 Conflict.
        dup_resp = self.client.post(
            "/api/auth/register",
            json={"name": "Alice 2", "email": "alice@example.com", "password": "StrongPass123!"},
        )
        self.assertEqual(dup_resp.status_code, 409)

        # Login with valid credentials must succeed and issue a valid token.
        login_resp = self.client.post(
            "/api/auth/login",
            json={"email": "alice@example.com", "password": "StrongPass123!"},
        )
        self.assertEqual(login_resp.status_code, 200, login_resp.text)
        login_data = login_resp.json()
        self.assertIn("access_token", login_data)

        me_resp = self.client.get(
            "/api/auth/me",
            headers=self._auth_headers(login_data["access_token"]),
        )
        self.assertEqual(me_resp.status_code, 200)
        self.assertEqual(me_resp.json()["email"], "alice@example.com")

    def test_invalid_credentials_rejected(self) -> None:
        self._register_user("Bob", "bob@example.com", "CorrectPass123!")

        wrong_pw = self.client.post(
            "/api/auth/login",
            json={"email": "bob@example.com", "password": "WrongPassword"},
        )
        self.assertEqual(wrong_pw.status_code, 401)

        unknown_user = self.client.post(
            "/api/auth/login",
            json={"email": "nobody@example.com", "password": "AnyPassword123"},
        )
        self.assertEqual(unknown_user.status_code, 401)

    def test_protected_endpoints_require_valid_jwt(self) -> None:
        fake_id = str(ObjectId())
        protected_calls = [
            ("GET", "/api/auth/me", {}),
            ("GET", "/api/documents", {}),
            ("POST", "/api/documents/upload", {"files": {"file": ("a.txt", b"hello", "text/plain")}}),
            ("DELETE", f"/api/documents/{fake_id}", {}),
            ("POST", "/api/qa/ask", {"json": {"question": "What is in the file?"}}),
        ]

        for method, path, kwargs in protected_calls:
            no_auth = self.client.request(method, path, **kwargs)
            self.assertEqual(no_auth.status_code, 401, f"{method} {path} allowed unauthenticated")

            bad_auth = self.client.request(
                method,
                path,
                headers=self._auth_headers("not.a.valid.jwt"),
                **kwargs,
            )
            self.assertEqual(bad_auth.status_code, 401, f"{method} {path} accepted invalid JWT")

    def test_document_ownership_and_cross_user_isolation(self) -> None:
        alice = self._register_user("Alice", "alice_iso@example.com", "AlicePass123!")
        bob = self._register_user("Bob", "bob_iso@example.com", "BobPass123!")

        alice_token = alice["access_token"]
        bob_token = bob["access_token"]

        # Alice uploads a secret TXT document.
        alice_upload = self.client.post(
            "/api/documents/upload",
            headers=self._auth_headers(alice_token),
            files={
                "file": (
                    "orion_secrets.txt",
                    b"Project Orion launch code is Cobalt-774 and the mission lead is Dr. Vega.",
                    "text/plain",
                )
            },
        )
        self.assertEqual(alice_upload.status_code, 201, alice_upload.text)
        alice_doc_id = alice_upload.json()["document_id"]
        self.assertTrue(ObjectId.is_valid(alice_doc_id))

        # Bob uploads a completely unrelated document.
        bob_upload = self.client.post(
            "/api/documents/upload",
            headers=self._auth_headers(bob_token),
            files={
                "file": (
                    "marine_biology.txt",
                    b"Coral reefs thrive in warm shallow tropical ocean waters.",
                    "text/plain",
                )
            },
        )
        self.assertEqual(bob_upload.status_code, 201, bob_upload.text)

        # Verify MongoDB metadata stores owner_id and document details.
        stored_alice_doc = self.test_db["documents"].find_one({"_id": ObjectId(alice_doc_id)})
        self.assertIsNotNone(stored_alice_doc)
        self.assertEqual(stored_alice_doc["owner_id"], alice["user"]["id"])
        self.assertEqual(stored_alice_doc["original_filename"], "orion_secrets.txt")
        self.assertEqual(stored_alice_doc["file_type"], "txt")
        self.assertEqual(stored_alice_doc["num_pages"], 1)
        self.assertGreaterEqual(stored_alice_doc["num_chunks"], 1)

        # Listing documents is strictly scoped to each user.
        alice_list = self.client.get("/api/documents", headers=self._auth_headers(alice_token))
        bob_list = self.client.get("/api/documents", headers=self._auth_headers(bob_token))
        self.assertEqual(alice_list.status_code, 200)
        self.assertEqual(bob_list.status_code, 200)
        self.assertEqual(alice_list.json()["files"], ["orion_secrets.txt"])
        self.assertEqual(bob_list.json()["files"], ["marine_biology.txt"])

        # Cross-user deletion must be blocked (403 Forbidden), even with Alice's exact document_id.
        cross_delete = self.client.delete(
            f"/api/documents/{alice_doc_id}",
            headers=self._auth_headers(bob_token),
        )
        self.assertEqual(cross_delete.status_code, 403)
        self.assertIsNotNone(self.test_db["documents"].find_one({"_id": ObjectId(alice_doc_id)}))

        # Invalid document ID format must be rejected cleanly.
        invalid_delete = self.client.delete(
            "/api/documents/not-a-valid-id",
            headers=self._auth_headers(bob_token),
        )
        self.assertEqual(invalid_delete.status_code, 400)

        # Cross-user FAISS retrieval prevention: Bob's index cannot retrieve Alice's Project Orion chunks.
        bob_matches = self.rag_service.retrieve_relevant_chunks(
            "What is the Project Orion launch code?",
            owner_id=bob["user"]["id"],
        )
        self.assertEqual(bob_matches, [])

        # Bob asking /api/qa/ask about Alice's document receives NOT_FOUND_MESSAGE with no citations.
        bob_qa = self.client.post(
            "/api/qa/ask",
            headers=self._auth_headers(bob_token),
            json={"question": "What is the Project Orion launch code?"},
        )
        self.assertEqual(bob_qa.status_code, 200, bob_qa.text)
        self.assertFalse(bob_qa.json()["grounded"])
        self.assertEqual(bob_qa.json()["sources"], [])

        # Alice's isolated retrieval DOES find her own document chunk with accurate citation metadata.
        alice_matches = self.rag_service.retrieve_relevant_chunks(
            "What is the Project Orion launch code?",
            owner_id=alice["user"]["id"],
        )
        self.assertGreaterEqual(len(alice_matches), 1)
        self.assertEqual(alice_matches[0]["filename"], "orion_secrets.txt")
        self.assertEqual(alice_matches[0]["owner_id"], alice["user"]["id"])

    def test_document_deletion_removes_metadata_file_and_vectors(self) -> None:
        alice = self._register_user("Alice Del", "alice_del@example.com", "AlicePass123!")
        token = alice["access_token"]
        user_id = alice["user"]["id"]

        up1 = self.client.post(
            "/api/documents/upload",
            headers=self._auth_headers(token),
            files={"file": ("doc_one.txt", b"Alpha architecture uses FastAPI.", "text/plain")},
        )
        up2 = self.client.post(
            "/api/documents/upload",
            headers=self._auth_headers(token),
            files={"file": ("doc_two.txt", b"Beta subsystem manages billing.", "text/plain")},
        )
        self.assertEqual(up1.status_code, 201)
        self.assertEqual(up2.status_code, 201)

        doc1_id = up1.json()["document_id"]
        doc2_id = up2.json()["document_id"]
        doc1_record = self.test_db["documents"].find_one({"_id": ObjectId(doc1_id)})
        doc1_path = Path(doc1_record["file_path"])
        self.assertTrue(doc1_path.exists())

        # Delete document 1: its Mongo record, file, and FAISS chunks disappear, while document 2 stays.
        del1 = self.client.delete(
            f"/api/documents/{doc1_id}",
            headers=self._auth_headers(token),
        )
        self.assertEqual(del1.status_code, 200, del1.text)
        self.assertEqual(del1.json()["remaining_indexed_chunks"], 1)
        self.assertIsNone(self.test_db["documents"].find_one({"_id": ObjectId(doc1_id)}))
        self.assertFalse(doc1_path.exists())

        # Searching for doc_one content should no longer find doc_one.
        matches_after_del1 = self.rag_service.retrieve_relevant_chunks(
            "Alpha architecture FastAPI",
            owner_id=user_id,
        )
        for match in matches_after_del1:
            self.assertNotEqual(match.get("document_id"), doc1_id)

        # Delete document 2: user's FAISS store becomes completely empty.
        del2 = self.client.delete(
            f"/api/documents/{doc2_id}",
            headers=self._auth_headers(token),
        )
        self.assertEqual(del2.status_code, 200)
        self.assertEqual(del2.json()["remaining_indexed_chunks"], 0)
        self.assertEqual(self.rag_service.get_vector_store(owner_id=user_id).total_chunks, 0)

    def test_expired_jwt_and_long_password_validation(self) -> None:
        user = self._register_user("Expiry User", "expiry@example.com", "ValidPass123!")

        expired_payload = {
            "sub": user["user"]["id"],
            "email": "expiry@example.com",
            "iat": datetime.now(timezone.utc) - timedelta(hours=2),
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
        }
        expired_token = jwt.encode(
            expired_payload,
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
        )

        me_resp = self.client.get(
            "/api/auth/me",
            headers=self._auth_headers(expired_token),
        )
        self.assertEqual(me_resp.status_code, 401)

        docs_resp = self.client.get(
            "/api/documents",
            headers=self._auth_headers(expired_token),
        )
        self.assertEqual(docs_resp.status_code, 401)

        # >72 UTF-8 byte password should return 400 (not 503).
        long_pw_resp = self.client.post(
            "/api/auth/register",
            json={
                "name": "Long Pw",
                "email": "longpw@example.com",
                "password": "é" * 40,
            },
        )
        self.assertEqual(long_pw_resp.status_code, 400)

    def test_pdf_docx_upload_persistence_and_file_size_limit(self) -> None:
        user = self._register_user("Persist User", "persist@example.com", "PersistPass123!")
        token = user["access_token"]
        user_id = user["user"]["id"]

        # Create real 2-page PDF bytes
        pdf_doc = pymupdf.open()
        p1 = pdf_doc.new_page()
        p1.insert_text((72, 72), "DocuMind Phase 5 overview on page one.")
        p2 = pdf_doc.new_page()
        p2.insert_text((72, 72), "FAISS vector persistence details are located on page two.")
        pdf_bytes = pdf_doc.tobytes()
        pdf_doc.close()

        pdf_up = self.client.post(
            "/api/documents/upload",
            headers=self._auth_headers(token),
            files={"file": ("persistence.pdf", pdf_bytes, "application/pdf")},
        )
        self.assertEqual(pdf_up.status_code, 201, pdf_up.text)
        self.assertEqual(pdf_up.json()["pages_extracted"], 2)

        # Create real DOCX bytes
        word_doc = docx.Document()
        word_doc.add_paragraph("MongoDB stores user accounts and document metadata.")
        docx_buffer = io.BytesIO()
        word_doc.save(docx_buffer)

        docx_up = self.client.post(
            "/api/documents/upload",
            headers=self._auth_headers(token),
            files={
                "file": (
                    "storage.docx",
                    docx_buffer.getvalue(),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
        )
        self.assertEqual(docx_up.status_code, 201, docx_up.text)

        # Simulate backend restart by creating a new RAGService pointed at the same FAISS directory.
        restarted_rag = RAGService(
            embedding_service=self.embedding_service,
            faiss_base_dir=self.tmp_path / "faiss_indexes",
        )
        matches = restarted_rag.retrieve_relevant_chunks(
            "Where are FAISS vector persistence details located?",
            owner_id=user_id,
        )
        self.assertGreaterEqual(len(matches), 1)
        self.assertEqual(matches[0]["filename"], "persistence.pdf")
        self.assertEqual(matches[0]["page_number"], 2)

        # Verify upload size limit returns 413 Content Too Large.
        orig_limit = settings.MAX_UPLOAD_SIZE_MB
        try:
            settings.MAX_UPLOAD_SIZE_MB = 0
            oversized = self.client.post(
                "/api/documents/upload",
                headers=self._auth_headers(token),
                files={"file": ("tiny.txt", b"hello world", "text/plain")},
            )
            self.assertEqual(oversized.status_code, 413)
        finally:
            settings.MAX_UPLOAD_SIZE_MB = orig_limit


if __name__ == "__main__":
    unittest.main()
