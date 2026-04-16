"use client";

import { useState, FormEvent, ChangeEvent } from "react";
import {
  submitQuery,
  submitFeedback,
  uploadDocument,
  listDocuments,
  AnswerResponse,
  QueryRequest,
  UploadError,
  DocumentInfo,
} from "./lib/api";

const STATUS_STYLES: Record<string, { label: string; color: string }> = {
  success: {
    label: "Success",
    color: "bg-green-100 text-green-800 border-green-200",
  },
  insufficient_evidence: {
    label: "Insufficient Evidence",
    color: "bg-yellow-100 text-yellow-800 border-yellow-200",
  },
  ambiguous_question: {
    label: "Ambiguous Question",
    color: "bg-orange-100 text-orange-800 border-orange-200",
  },
  conflicting_sources: {
    label: "Conflicting Sources",
    color: "bg-red-100 text-red-800 border-red-200",
  },
};

function StatusBadge({ status }: { status: string }) {
  const style = STATUS_STYLES[status] || {
    label: status,
    color: "bg-gray-100 text-gray-800 border-gray-200",
  };
  return (
    <span
      className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-medium border ${style.color}`}
    >
      {style.label}
    </span>
  );
}

export default function QueryPage() {
  // Query state
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AnswerResponse | null>(null);

  // Feedback state
  const [feedbackSent, setFeedbackSent] = useState(false);
  const [feedbackLoading, setFeedbackLoading] = useState(false);
  const [feedbackComment, setFeedbackComment] = useState("");
  const [feedbackError, setFeedbackError] = useState<string | null>(null);

  // Upload state
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadTitleNumber, setUploadTitleNumber] = useState("");
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState<{
    document_id: string;
    filename: string;
    message: string;
  } | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);

  // Error modal state
  const [modalMessage, setModalMessage] = useState<string | null>(null);

  // Documents modal state
  const [docsModalOpen, setDocsModalOpen] = useState(false);
  const [docsLoading, setDocsLoading] = useState(false);
  const [docsList, setDocsList] = useState<DocumentInfo[]>([]);
  const [docsError, setDocsError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!question.trim()) return;

    setLoading(true);
    setError(null);
    setResult(null);
    setFeedbackSent(false);
    setFeedbackComment("");
    setFeedbackError(null);

    const request: QueryRequest = {
      question: question.trim(),
    };

    try {
      const data = await submitQuery(request);
      setResult(data);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "An unexpected error occurred",
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleFeedback(isUseful: boolean) {
    if (!result || feedbackSent) return;

    setFeedbackLoading(true);
    setFeedbackError(null);

    try {
      await submitFeedback({
        query_id: result.query_id,
        question,
        answer_status: result.status,
        is_useful: isUseful,
        is_grounded: true,
        comment: feedbackComment,
      });
      setFeedbackSent(true);
    } catch (err) {
      setFeedbackError(
        err instanceof Error ? err.message : "Failed to submit feedback",
      );
    } finally {
      setFeedbackLoading(false);
    }
  }

  function handleFileChange(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0] ?? null;
    setUploadFile(file);
    setUploadResult(null);
    setUploadError(null);
  }

  async function handleUpload() {
    if (!uploadFile) return;

    const titleNum = parseInt(uploadTitleNumber, 10);
    if (!titleNum || titleNum < 1) {
      setModalMessage("Please enter a valid Title Number (positive integer).");
      return;
    }

    setUploading(true);
    setUploadError(null);
    setUploadResult(null);

    try {
      const res = await uploadDocument(uploadFile, titleNum);
      setUploadResult({
        document_id: res.document_id,
        filename: res.filename,
        message: res.message,
      });
      setUploadFile(null);
      setUploadTitleNumber("");
      const fileInput = document.getElementById(
        "fileUpload",
      ) as HTMLInputElement;
      if (fileInput) fileInput.value = "";
    } catch (err) {
      const uploadErr = err as UploadError;
      if (uploadErr.statusCode === 409) {
        setModalMessage(uploadErr.message);
      } else {
        setUploadError(err instanceof Error ? err.message : "Upload failed");
      }
    } finally {
      setUploading(false);
    }
  }

  async function handleOpenDocuments() {
    setDocsModalOpen(true);
    setDocsLoading(true);
    setDocsError(null);

    try {
      const response = await listDocuments();
      setDocsList(response.documents);
    } catch (err) {
      setDocsError(
        err instanceof Error ? err.message : "Failed to load documents",
      );
    } finally {
      setDocsLoading(false);
    }
  }

  return (
    <div className="max-w-4xl mx-auto px-6 py-8">
      {/* Header */}
      <div className="mb-8 flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">
            Legal Document Query
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Ask questions about legal documents and receive AI-powered analysis
            with citations.
          </p>
        </div>
        <button
          type="button"
          onClick={handleOpenDocuments}
          className="flex items-center gap-2 px-4 py-2 rounded-lg border border-gray-300 text-sm font-medium text-gray-700 hover:bg-gray-50 transition-colors"
        >
          <svg
            className="w-4 h-4"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
            strokeWidth={2}
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M19.5 14.25v-2.625a3.375 3.375 0 00-3.375-3.375h-1.5A1.125 1.125 0 0113.5 7.125v-1.5a3.375 3.375 0 00-3.375-3.375H8.25m0 12.75h7.5m-7.5 3H12M10.5 2.25H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 00-9-9z"
            />
          </svg>
          Documents
        </button>
      </div>

      {/* Upload Section */}
      <div className="card p-6 mb-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-2">
          Upload Document
        </h2>
        <p className="text-sm text-gray-500 mb-4">
          Upload a PDF legal document for analysis. The document will be parsed,
          chunked, and indexed automatically.
        </p>

        <div className="flex flex-col sm:flex-row items-start sm:items-end gap-3">
          <div className="flex-1 w-full">
            <input
              id="fileUpload"
              type="file"
              accept=".pdf"
              onChange={handleFileChange}
              disabled={uploading}
              className="block w-full text-sm text-gray-500
                file:mr-4 file:py-2 file:px-4
                file:rounded-lg file:border-0
                file:text-sm file:font-medium
                file:bg-blue-50 file:text-blue-700
                hover:file:bg-blue-100
                disabled:opacity-50"
            />
          </div>
          <div className="w-full sm:w-32">
            <label
              htmlFor="titleNumber"
              className="block text-xs font-medium text-gray-600 mb-1"
            >
              Title Number
            </label>
            <input
              id="titleNumber"
              type="number"
              min="1"
              placeholder="e.g. 1"
              value={uploadTitleNumber}
              onChange={(e) => setUploadTitleNumber(e.target.value)}
              disabled={uploading}
              className="input-field text-sm"
            />
          </div>
          <button
            type="button"
            onClick={handleUpload}
            disabled={!uploadFile || !uploadTitleNumber || uploading}
            className="btn-primary whitespace-nowrap"
          >
            {uploading ? (
              <span className="flex items-center gap-2">
                <svg
                  className="animate-spin h-4 w-4"
                  viewBox="0 0 24 24"
                  fill="none"
                >
                  <circle
                    className="opacity-25"
                    cx="12"
                    cy="12"
                    r="10"
                    stroke="currentColor"
                    strokeWidth="4"
                  />
                  <path
                    className="opacity-75"
                    fill="currentColor"
                    d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
                  />
                </svg>
                Uploading...
              </span>
            ) : (
              "Upload PDF"
            )}
          </button>
        </div>

        {uploadResult && (
          <div className="mt-4 flex items-center gap-2 text-green-700 bg-green-50 rounded-lg px-4 py-3">
            <svg
              className="w-5 h-5 flex-shrink-0"
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path
                fillRule="evenodd"
                d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.857-9.809a.75.75 0 00-1.214-.882l-3.483 4.79-1.88-1.88a.75.75 0 10-1.06 1.061l2.5 2.5a.75.75 0 001.137-.089l4-5.5z"
                clipRule="evenodd"
              />
            </svg>
            <div>
              <p className="text-sm font-medium">{uploadResult.message}</p>
              <p className="text-xs text-green-600 mt-0.5">
                File: {uploadResult.filename} &middot; ID:{" "}
                {uploadResult.document_id}
              </p>
            </div>
          </div>
        )}

        {uploadError && (
          <div className="mt-4 text-sm text-red-600 bg-red-50 rounded-lg px-4 py-3">
            {uploadError}
          </div>
        )}
      </div>

      {/* Query Form */}
      <form onSubmit={handleSubmit} className="card p-6 mb-6">
        <div className="mb-4">
          <label
            htmlFor="question"
            className="block text-sm font-medium text-gray-700 mb-2"
          >
            Legal Question
          </label>
          <textarea
            id="question"
            rows={4}
            className="input-field resize-y"
            placeholder="Enter your legal question here... e.g., What does 2 CFR § 25.205 say about noncompliance?"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            disabled={loading}
          />
        </div>

        <button
          type="submit"
          className="btn-primary w-full sm:w-auto"
          disabled={loading || !question.trim()}
        >
          {loading ? (
            <span className="flex items-center justify-center gap-2">
              <svg
                className="animate-spin h-4 w-4"
                viewBox="0 0 24 24"
                fill="none"
              >
                <circle
                  className="opacity-25"
                  cx="12"
                  cy="12"
                  r="10"
                  stroke="currentColor"
                  strokeWidth="4"
                />
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
                />
              </svg>
              Analyzing...
            </span>
          ) : (
            "Submit Query"
          )}
        </button>
      </form>

      {/* Error */}
      {error && (
        <div className="card border-red-200 bg-red-50 p-5 mb-6">
          <div className="flex items-start gap-3">
            <svg
              className="w-5 h-5 text-red-500 mt-0.5 flex-shrink-0"
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path
                fillRule="evenodd"
                d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.28 7.22a.75.75 0 00-1.06 1.06L8.94 10l-1.72 1.72a.75.75 0 101.06 1.06L10 11.06l1.72 1.72a.75.75 0 101.06-1.06L11.06 10l1.72-1.72a.75.75 0 00-1.06-1.06L10 8.94 8.28 7.22z"
                clipRule="evenodd"
              />
            </svg>
            <div>
              <h3 className="text-sm font-semibold text-red-800">
                Query Failed
              </h3>
              <p className="text-sm text-red-700 mt-1">{error}</p>
            </div>
          </div>
        </div>
      )}

      {/* Loading state */}
      {loading && (
        <div className="card p-12 mb-6 flex flex-col items-center justify-center text-gray-500">
          <svg
            className="animate-spin h-8 w-8 text-blue-500 mb-4"
            viewBox="0 0 24 24"
            fill="none"
          >
            <circle
              className="opacity-25"
              cx="12"
              cy="12"
              r="10"
              stroke="currentColor"
              strokeWidth="4"
            />
            <path
              className="opacity-75"
              fill="currentColor"
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
            />
          </svg>
          <p className="text-sm font-medium">Analyzing your question...</p>
          <p className="text-xs text-gray-400 mt-1">
            Searching documents and generating response
          </p>
        </div>
      )}

      {/* Results */}
      {result && !loading && (
        <div className="space-y-5">
          {/* Answer Card */}
          <div className="card p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900">Answer</h2>
              <StatusBadge status={result.status} />
            </div>

            <div
              className="prose text-sm text-gray-700"
              dangerouslySetInnerHTML={{
                __html: result.answer_markdown
                  .replace(/\n/g, "<br />")
                  .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
                  .replace(/\*(.*?)\*/g, "<em>$1</em>"),
              }}
            />
          </div>

          {/* Citations */}
          {result.citations.length > 0 && (
            <div className="card p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-3">
                Citations
              </h2>
              <ul className="space-y-2">
                {result.citations.map((cite, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm">
                    <span className="inline-flex items-center justify-center w-6 h-6 rounded-full bg-blue-100 text-blue-700 text-xs font-medium flex-shrink-0 mt-0.5">
                      {i + 1}
                    </span>
                    <span className="text-gray-700 font-mono text-xs bg-gray-50 px-2 py-1 rounded">
                      {cite.citation_label}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Limitations */}
          {result.limitations.length > 0 && (
            <div className="card p-6 border-yellow-200 bg-yellow-50">
              <h2 className="text-lg font-semibold text-yellow-800 mb-3">
                Limitations
              </h2>
              <ul className="space-y-1.5">
                {result.limitations.map((lim, i) => (
                  <li
                    key={i}
                    className="flex items-start gap-2 text-sm text-yellow-700"
                  >
                    <svg
                      className="w-4 h-4 mt-0.5 flex-shrink-0"
                      fill="currentColor"
                      viewBox="0 0 20 20"
                    >
                      <path
                        fillRule="evenodd"
                        d="M8.485 2.495c.673-1.167 2.357-1.167 3.03 0l6.28 10.875c.673 1.167-.17 2.625-1.516 2.625H3.72c-1.347 0-2.189-1.458-1.515-2.625L8.485 2.495zM10 5a.75.75 0 01.75.75v3.5a.75.75 0 01-1.5 0v-3.5A.75.75 0 0110 5zm0 9a1 1 0 100-2 1 1 0 000 2z"
                        clipRule="evenodd"
                      />
                    </svg>
                    {lim}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Feedback Section */}
          <div className="card p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-3">
              Feedback
            </h2>

            {feedbackSent ? (
              <div className="flex items-center gap-2 text-green-700 bg-green-50 rounded-lg px-4 py-3">
                <svg
                  className="w-5 h-5"
                  fill="currentColor"
                  viewBox="0 0 20 20"
                >
                  <path
                    fillRule="evenodd"
                    d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.857-9.809a.75.75 0 00-1.214-.882l-3.483 4.79-1.88-1.88a.75.75 0 10-1.06 1.061l2.5 2.5a.75.75 0 001.137-.089l4-5.5z"
                    clipRule="evenodd"
                  />
                </svg>
                <span className="text-sm font-medium">
                  Thank you for your feedback!
                </span>
              </div>
            ) : (
              <div>
                <p className="text-sm text-gray-600 mb-3">
                  Was this answer helpful?
                </p>

                <div className="mb-4">
                  <textarea
                    className="input-field"
                    rows={2}
                    placeholder="Optional: add a comment about this answer..."
                    value={feedbackComment}
                    onChange={(e) => setFeedbackComment(e.target.value)}
                    disabled={feedbackLoading}
                  />
                </div>

                <div className="flex items-center gap-3">
                  <button
                    type="button"
                    onClick={() => handleFeedback(true)}
                    disabled={feedbackLoading}
                    className="flex items-center gap-2 px-4 py-2 rounded-lg border border-gray-300 text-sm font-medium text-gray-700 hover:bg-green-50 hover:border-green-300 hover:text-green-700 transition-colors disabled:opacity-50"
                  >
                    Helpful
                  </button>

                  <button
                    type="button"
                    onClick={() => handleFeedback(false)}
                    disabled={feedbackLoading}
                    className="flex items-center gap-2 px-4 py-2 rounded-lg border border-gray-300 text-sm font-medium text-gray-700 hover:bg-red-50 hover:border-red-300 hover:text-red-700 transition-colors disabled:opacity-50"
                  >
                    Not Helpful
                  </button>

                  {feedbackLoading && (
                    <svg
                      className="animate-spin h-5 w-5 text-gray-400"
                      viewBox="0 0 24 24"
                      fill="none"
                    >
                      <circle
                        className="opacity-25"
                        cx="12"
                        cy="12"
                        r="10"
                        stroke="currentColor"
                        strokeWidth="4"
                      />
                      <path
                        className="opacity-75"
                        fill="currentColor"
                        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
                      />
                    </svg>
                  )}
                </div>

                {feedbackError && (
                  <p className="text-sm text-red-600 mt-3">{feedbackError}</p>
                )}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Documents Modal */}
      {docsModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
          <div className="bg-white rounded-xl shadow-xl max-w-lg w-full mx-4 max-h-[80vh] flex flex-col">
            <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200">
              <h3 className="text-lg font-semibold text-gray-900">
                Ingested Documents
              </h3>
              <button
                type="button"
                onClick={() => setDocsModalOpen(false)}
                className="text-gray-400 hover:text-gray-600"
              >
                <svg
                  className="w-5 h-5"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                  strokeWidth={2}
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    d="M6 18L18 6M6 6l12 12"
                  />
                </svg>
              </button>
            </div>

            <div className="flex-1 overflow-y-auto px-6 py-4">
              {docsLoading && (
                <div className="flex items-center justify-center py-8 text-gray-500">
                  <svg
                    className="animate-spin h-6 w-6 mr-2"
                    viewBox="0 0 24 24"
                    fill="none"
                  >
                    <circle
                      className="opacity-25"
                      cx="12"
                      cy="12"
                      r="10"
                      stroke="currentColor"
                      strokeWidth="4"
                    />
                    <path
                      className="opacity-75"
                      fill="currentColor"
                      d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
                    />
                  </svg>
                  Loading...
                </div>
              )}

              {docsError && (
                <div className="text-sm text-red-600 bg-red-50 rounded-lg px-4 py-3">
                  {docsError}
                </div>
              )}

              {!docsLoading && !docsError && docsList.length === 0 && (
                <p className="text-sm text-gray-500 text-center py-8">
                  No documents have been ingested yet.
                </p>
              )}

              {!docsLoading && docsList.length > 0 && (
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider border-b">
                      <th className="py-2 pr-3">Title #</th>
                      <th className="py-2 pr-3">Filename</th>
                      <th className="py-2 pr-3">Status</th>
                      <th className="py-2">Updated</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {docsList.map((doc) => (
                      <tr key={doc.document_id}>
                        <td className="py-2.5 pr-3 font-medium text-gray-900">
                          {doc.title_number ?? "—"}
                        </td>
                        <td className="py-2.5 pr-3 text-gray-600 truncate max-w-[150px]">
                          {doc.source_filename ?? "—"}
                        </td>
                        <td className="py-2.5 pr-3">
                          <span
                            className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${
                              doc.status === "completed"
                                ? "bg-green-100 text-green-800"
                                : doc.status === "processing"
                                  ? "bg-blue-100 text-blue-800"
                                  : doc.status === "failed"
                                    ? "bg-red-100 text-red-800"
                                    : "bg-gray-100 text-gray-800"
                            }`}
                          >
                            {doc.status}
                          </span>
                          {doc.status === "failed" && doc.error_message && (
                            <p className="text-xs text-red-600 mt-1 max-w-[200px] break-words">
                              {doc.error_message}
                            </p>
                          )}
                        </td>
                        <td className="py-2.5 text-gray-400 text-xs">
                          {doc.updated_at
                            ? new Date(doc.updated_at).toLocaleString()
                            : "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>

            <div className="flex justify-end px-6 py-3 border-t border-gray-200">
              <button
                type="button"
                onClick={() => setDocsModalOpen(false)}
                className="btn-primary"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Error Modal */}
      {modalMessage && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full mx-4 p-6">
            <div className="flex items-start gap-3 mb-4">
              <svg
                className="w-6 h-6 text-red-500 flex-shrink-0 mt-0.5"
                fill="currentColor"
                viewBox="0 0 20 20"
              >
                <path
                  fillRule="evenodd"
                  d="M8.485 2.495c.673-1.167 2.357-1.167 3.03 0l6.28 10.875c.673 1.167-.17 2.625-1.516 2.625H3.72c-1.347 0-2.189-1.458-1.515-2.625L8.485 2.495zM10 5a.75.75 0 01.75.75v3.5a.75.75 0 01-1.5 0v-3.5A.75.75 0 0110 5zm0 9a1 1 0 100-2 1 1 0 000 2z"
                  clipRule="evenodd"
                />
              </svg>
              <div>
                <h3 className="text-lg font-semibold text-gray-900">
                  Upload Error
                </h3>
                <p className="text-sm text-gray-600 mt-1">{modalMessage}</p>
              </div>
            </div>
            <div className="flex justify-end">
              <button
                type="button"
                onClick={() => setModalMessage(null)}
                className="btn-primary"
              >
                OK
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
