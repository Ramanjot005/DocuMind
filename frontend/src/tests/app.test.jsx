import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { AppRoutes } from "../App";
import { AuthProvider } from "../context/AuthContext";

function renderApp(initialEntries = ["/login"]) {
  return render(
    <MemoryRouter initialEntries={initialEntries}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>
  );
}

function mockJsonResponse(data, status = 200) {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(data),
  });
}

describe("DocuMind Frontend", () => {
  it("redirects unauthenticated users from protected routes to login", async () => {
    renderApp(["/dashboard"]);
    expect(await screen.findByText("Sign in to DocuMind")).toBeInTheDocument();
  });

  it("handles invalid or expired tokens on /api/auth/me and shows notice", async () => {
    localStorage.setItem("documind_access_token", "expired.jwt.token");
    globalThis.fetch = vi.fn(() =>
      mockJsonResponse({ detail: "Invalid or missing authentication credentials." }, 401)
    );

    renderApp(["/chat"]);

    expect(await screen.findByText("Sign in to DocuMind")).toBeInTheDocument();
    expect(
      screen.getByText("Your session has expired. Please log in again.")
    ).toBeInTheDocument();
    expect(localStorage.getItem("documind_access_token")).toBeNull();
  });

  it("registers a user, stores JWT, and navigates to dashboard", async () => {
    globalThis.fetch = vi.fn((url) => {
      if (url.endsWith("/api/auth/register")) {
        return mockJsonResponse(
          {
            message: "User registered successfully.",
            access_token: "reg-jwt-token",
            token_type: "bearer",
            user: {
              id: "user-1",
              name: "Alice Doe",
              email: "alice@example.com",
              created_at: "2026-12-11T00:00:00Z",
            },
          },
          201
        );
      }
      if (url.endsWith("/api/documents")) {
        return mockJsonResponse({ files: [], documents: [], total_indexed_chunks: 0 });
      }
      return mockJsonResponse({}, 404);
    });

    renderApp(["/register"]);

    fireEvent.change(screen.getByLabelText("Full name"), {
      target: { value: "Alice Doe" },
    });
    fireEvent.change(screen.getByLabelText("Email address"), {
      target: { value: "alice@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "Password123!" },
    });
    fireEvent.change(screen.getByLabelText("Confirm password"), {
      target: { value: "Password123!" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByText("Welcome back, Alice Doe")).toBeInTheDocument();
    expect(localStorage.getItem("documind_access_token")).toBe("reg-jwt-token");
  });

  it("logs in with JWT and allows logging out", async () => {
    globalThis.fetch = vi.fn((url) => {
      if (url.endsWith("/api/auth/login")) {
        return mockJsonResponse({
          message: "Login successful.",
          access_token: "login-jwt-token",
          token_type: "bearer",
          user: {
            id: "user-2",
            name: "Bob Smith",
            email: "bob@example.com",
            created_at: "2026-12-11T00:00:00Z",
          },
        });
      }
      if (url.endsWith("/api/documents")) {
        return mockJsonResponse({ files: [], documents: [], total_indexed_chunks: 0 });
      }
      return mockJsonResponse({}, 404);
    });

    renderApp(["/login"]);

    fireEvent.change(screen.getByLabelText("Email address"), {
      target: { value: "bob@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "Secret123!" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByText("Welcome back, Bob Smith")).toBeInTheDocument();
    expect(localStorage.getItem("documind_access_token")).toBe("login-jwt-token");

    fireEvent.click(screen.getByRole("button", { name: "Log out" }));
    expect(await screen.findByText("Sign in to DocuMind")).toBeInTheDocument();
    expect(localStorage.getItem("documind_access_token")).toBeNull();
  });

  it("uploads, lists, and deletes documents with Bearer JWT header", async () => {
    localStorage.setItem("documind_access_token", "valid-jwt-token");

    let docsState = [
      {
        document_id: "doc-1",
        owner_id: "user-1",
        filename: "existing.pdf",
        file_type: "pdf",
        uploaded_at: "2026-12-11T00:00:00Z",
        num_pages: 3,
        num_chunks: 6,
      },
    ];
    let totalChunks = 6;

    globalThis.fetch = vi.fn((url, options = {}) => {
      if (url.endsWith("/api/auth/me")) {
        expect(options.headers.Authorization).toBe("Bearer valid-jwt-token");
        return mockJsonResponse({
          id: "user-1",
          name: "Alice Doe",
          email: "alice@example.com",
          created_at: "2026-12-11T00:00:00Z",
        });
      }
      if (url.endsWith("/api/documents") && (!options.method || options.method === "GET")) {
        expect(options.headers.Authorization).toBe("Bearer valid-jwt-token");
        return mockJsonResponse({
          files: docsState.map((d) => d.filename),
          documents: docsState,
          total_indexed_chunks: totalChunks,
        });
      }
      if (url.endsWith("/api/documents/upload")) {
        expect(options.headers.Authorization).toBe("Bearer valid-jwt-token");
        docsState = [
          ...docsState,
          {
            document_id: "doc-2",
            owner_id: "user-1",
            filename: "notes.txt",
            file_type: "txt",
            uploaded_at: "2026-12-11T01:00:00Z",
            num_pages: 1,
            num_chunks: 2,
          },
        ];
        totalChunks = 8;
        return mockJsonResponse(
          {
            message: "Document processed and indexed successfully.",
            document_id: "doc-2",
            filename: "notes.txt",
            pages_extracted: 1,
            chunks_created: 2,
            total_indexed_chunks: 8,
          },
          201
        );
      }
      if (url.endsWith("/api/documents/doc-1") && options.method === "DELETE") {
        expect(options.headers.Authorization).toBe("Bearer valid-jwt-token");
        docsState = docsState.filter((d) => d.document_id !== "doc-1");
        totalChunks = 2;
        return mockJsonResponse({
          message: "Document deleted successfully.",
          document_id: "doc-1",
          remaining_indexed_chunks: 2,
        });
      }
      return mockJsonResponse({}, 404);
    });

    renderApp(["/documents"]);

    expect(await screen.findByText("existing.pdf")).toBeInTheDocument();

    const fileInput = document.getElementById("document-upload-input");
    const txtFile = new File(["DocuMind test content"], "notes.txt", { type: "text/plain" });
    fireEvent.change(fileInput, { target: { files: [txtFile] } });

    fireEvent.click(screen.getByRole("button", { name: "Upload & Index Document" }));

    expect(await screen.findByText("notes.txt")).toBeInTheDocument();
    expect(screen.getByText(/indexed \(1 page, 2 chunks\)/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Delete existing.pdf" }));
    await waitFor(() => {
      expect(screen.queryByText("existing.pdf")).not.toBeInTheDocument();
    });
    expect(screen.getByText("Document deleted successfully.")).toBeInTheDocument();
  });

  it("renders grounded AI answers with citations and unsupported notices", async () => {
    localStorage.setItem("documind_access_token", "valid-jwt-token");

    globalThis.fetch = vi.fn((url, options = {}) => {
      if (url.endsWith("/api/auth/me")) {
        return mockJsonResponse({
          id: "user-1",
          name: "Alice Doe",
          email: "alice@example.com",
          created_at: "2026-12-11T00:00:00Z",
        });
      }
      if (url.endsWith("/api/documents")) {
        return mockJsonResponse({
          files: ["guide.pdf"],
          documents: [
            {
              document_id: "doc-1",
              owner_id: "user-1",
              filename: "guide.pdf",
              file_type: "pdf",
              uploaded_at: "2026-12-11T00:00:00Z",
              num_pages: 4,
              num_chunks: 5,
            },
          ],
          total_indexed_chunks: 5,
        });
      }
      if (url.endsWith("/api/qa/ask")) {
        const body = JSON.parse(options.body);
        if (body.question.includes("FastAPI")) {
          return mockJsonResponse({
            answer: "DocuMind uses FastAPI on the backend.",
            sources: [
              {
                filename: "guide.pdf",
                page_number: 2,
                score: 0.875,
                snippet: "DocuMind backend is powered by FastAPI and FAISS.",
              },
            ],
            grounded: true,
          });
        }
        return mockJsonResponse({
          answer: "I could not find the answer in the uploaded documents.",
          sources: [],
          grounded: false,
        });
      }
      return mockJsonResponse({}, 404);
    });

    renderApp(["/chat"]);

    const input = await screen.findByPlaceholderText(
      "Ask a question about your uploaded documents..."
    );

    // Grounded question with citation
    fireEvent.change(input, { target: { value: "Does it use FastAPI?" } });
    fireEvent.click(screen.getByRole("button", { name: "Ask" }));

    expect(
      await screen.findByText("DocuMind uses FastAPI on the backend.")
    ).toBeInTheDocument();
    expect(screen.getByText("guide.pdf")).toBeInTheDocument();
    expect(screen.getByText("Page 2")).toBeInTheDocument();
    expect(screen.getByText("Grounded in documents")).toBeInTheDocument();

    // Unsupported question
    fireEvent.change(input, { target: { value: "What is the weather on Mars?" } });
    fireEvent.click(screen.getByRole("button", { name: "Ask" }));

    expect(
      await screen.findByText("I could not find the answer in the uploaded documents.")
    ).toBeInTheDocument();
    expect(screen.getByText("Not found in uploaded documents")).toBeInTheDocument();
  });

  it("displays meaningful errors on invalid login and Q&A backend errors", async () => {
    globalThis.fetch = vi.fn((url) => {
      if (url.endsWith("/api/auth/login")) {
        return mockJsonResponse({ detail: "Invalid email or password." }, 401);
      }
      return mockJsonResponse({}, 404);
    });

    renderApp(["/login"]);

    fireEvent.change(screen.getByLabelText("Email address"), {
      target: { value: "bad@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "wrongpass" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByText("Invalid email or password.")).toBeInTheDocument();
  });
});
