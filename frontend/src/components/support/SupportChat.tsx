import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { api } from "../../api/client";

export default function SupportChat() {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [showTicketForm, setShowTicketForm] = useState(false);
  const [ticketTitle, setTicketTitle] = useState("");
  const [ticketDescription, setTicketDescription] = useState("");
  const listRef = useRef<HTMLDivElement>(null);
  const queryClient = useQueryClient();

  const historyQuery = useQuery({
    queryKey: ["support-chat-history"],
    queryFn: () => api.getSupportChatHistory(),
    enabled: open,
  });

  const sendMutation = useMutation({
    mutationFn: (content: string) => api.sendSupportMessage(content),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["support-chat-history"] });
    },
  });

  const ticketMutation = useMutation({
    mutationFn: () => api.createSupportTicket(ticketTitle.trim(), ticketDescription.trim()),
    onSuccess: () => {
      setTicketTitle("");
      setTicketDescription("");
      setShowTicketForm(false);
      void queryClient.invalidateQueries({ queryKey: ["support-chat-history"] });
    },
  });

  useEffect(() => {
    if (!open) return;
    const el = listRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [open, historyQuery.data?.messages, sendMutation.isSuccess]);

  const sessionHours = historyQuery.data?.session_context_hours ?? 2;

  return (
    <>
      <button
        type="button"
        className="support-launcher"
        aria-label="Open customer support chat"
        title="Customer support"
        onClick={() => setOpen((v) => !v)}
      >
        ✦
      </button>

      {open ? (
        <div className="support-panel" role="dialog" aria-label="Customer support chat">
          <div className="support-panel__head">
            <div>
              <strong>Customer support</strong>
              <div className="support-panel__hint">
                AI uses only the last {sessionHours}h as context; full chat is saved here.
              </div>
            </div>
            <button type="button" className="btn-icon-close" onClick={() => setOpen(false)} aria-label="Close chat">
              ×
            </button>
          </div>

          <div ref={listRef} className="support-panel__scroll">
            {historyQuery.isLoading ? <span className="text-muted">Loading conversation…</span> : null}
            {historyQuery.isError ? <span className="text-error">Could not load chat. Is the API running?</span> : null}
            {(historyQuery.data?.messages ?? []).map((m) => (
              <div
                key={m.id}
                className={`support-msg${m.role === "user" ? " support-msg--user" : " support-msg--assistant"}`}
              >
                {m.content}
              </div>
            ))}
            {sendMutation.isPending ? <span className="text-muted">Assistant is typing…</span> : null}
          </div>

          {showTicketForm ? (
            <div className="support-ticket">
              <label htmlFor="support-ticket-title">Feature / feedback ticket</label>
              <input
                id="support-ticket-title"
                placeholder="Short title"
                value={ticketTitle}
                onChange={(e) => setTicketTitle(e.target.value)}
              />
              <textarea
                placeholder="Describe the idea or issue for admins / agents"
                value={ticketDescription}
                onChange={(e) => setTicketDescription(e.target.value)}
                rows={3}
              />
              <div style={{ display: "flex", gap: "0.5rem", justifyContent: "flex-end" }}>
                <button type="button" className="btn-ghost" onClick={() => setShowTicketForm(false)}>
                  Cancel
                </button>
                <button
                  type="button"
                  className="btn-primary"
                  disabled={ticketMutation.isPending || !ticketTitle.trim() || !ticketDescription.trim()}
                  onClick={() => ticketMutation.mutate()}
                >
                  Submit ticket
                </button>
              </div>
              {ticketMutation.isError ? <span className="text-error">Submit failed.</span> : null}
              {ticketMutation.isSuccess ? <span className="text-success">Ticket logged. Thank you!</span> : null}
            </div>
          ) : (
            <button type="button" className="support-link" onClick={() => setShowTicketForm(true)}>
              Suggest a feature or leave structured feedback
            </button>
          )}

          <form
            className="support-panel__form"
            onSubmit={(e) => {
              e.preventDefault();
              const t = input.trim();
              if (!t || sendMutation.isPending) return;
              setInput("");
              sendMutation.mutate(t);
            }}
          >
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about the product…"
              rows={2}
            />
            <button type="submit" className="btn-primary" disabled={sendMutation.isPending || !input.trim()}>
              Send
            </button>
          </form>
        </div>
      ) : null}
    </>
  );
}
