export default function ChatMessage({ message }) {
  const isUser = message.role === "user";

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="max-w-2xl rounded-2xl rounded-br-md bg-gradient-to-r from-blue-600 to-indigo-600 text-white px-4 py-3 text-sm shadow-xs">
          <p className="whitespace-pre-wrap leading-relaxed">{message.content}</p>
        </div>
      </div>
    );
  }

  const hasSources = Array.isArray(message.sources) && message.sources.length > 0;
  const isUnsupported = message.grounded === false;

  return (
    <div className="flex justify-start">
      <div className="max-w-3xl w-full bg-white border border-slate-200 rounded-2xl rounded-bl-md p-5 shadow-xs space-y-3">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className="inline-flex h-6 w-6 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600 text-xs font-bold border border-indigo-100">
              AI
            </span>
            <span className="text-xs font-semibold text-slate-700">
              DocuMind Assistant
            </span>
          </div>

          {isUnsupported ? (
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-amber-50 text-amber-800 border border-amber-200">
              Not found in uploaded documents
            </span>
          ) : (
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">
              Grounded in documents
            </span>
          )}
        </div>

        <p className="text-sm text-slate-800 whitespace-pre-wrap leading-relaxed">
          {message.content}
        </p>

        {isUnsupported && (
          <div className="rounded-xl bg-amber-50/70 border border-amber-200 px-3.5 py-2.5 text-xs text-amber-900">
            No matching evidence was found in your uploaded documents to support an answer.
          </div>
        )}

        {hasSources && (
          <div className="pt-3 border-t border-slate-100 space-y-2">
            <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
              Source Citations
            </p>
            <div className="grid gap-2 sm:grid-cols-2">
              {message.sources.map((source, idx) => (
                <div
                  key={`${source.filename}-${source.page_number}-${idx}`}
                  className="rounded-xl border border-slate-200 bg-slate-50/80 p-3 space-y-1"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-indigo-700 truncate">
                      {source.filename}
                    </span>
                    <span className="text-xs font-medium px-2 py-0.5 rounded-md bg-white border border-slate-200 text-slate-700 shrink-0">
                      Page {source.page_number}
                    </span>
                  </div>
                  {source.snippet && (
                    <p className="text-xs text-slate-600 line-clamp-3 leading-relaxed">
                      “{source.snippet}”
                    </p>
                  )}
                  {typeof source.score === "number" && (
                    <p className="text-[11px] text-slate-400">
                      Relevance score: {(source.score * 100).toFixed(1)}%
                    </p>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
