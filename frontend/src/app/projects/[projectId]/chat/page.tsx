"use client";

import {
  ArrowUp,
  Bot,
  FileText,
  MessageSquarePlus,
  Sparkles,
  UserRound,
} from "lucide-react";
import { useParams } from "next/navigation";
import {
  type FormEvent,
  type KeyboardEvent,
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";

import { AppShell } from "@/components/AppShell";
import {
  ApiError,
  documentDownloadUrl,
  formatDate,
  getConversation,
  listConversations,
  askQuestion,
} from "@/lib/api";
import type { Conversation, ConversationSummary } from "@/lib/types";

export default function ChatPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [conversation, setConversation] = useState<Conversation | null>(null);
  const [loadedConversationId, setLoadedConversationId] = useState("");
  const [question, setQuestion] = useState("");
  const [loadingList, setLoadingList] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const messagesRef = useRef<HTMLDivElement>(null);

  const fetchConversations = useCallback(
    () => listConversations(projectId),
    [projectId],
  );

  useEffect(() => {
    let active = true;
    fetchConversations()
      .then((results) => {
        if (!active) return;
        setConversations(results);
        setSelectedId((current) =>
          current && results.some((item) => item.id === current)
            ? current
            : results[0]?.id ?? "",
        );
      })
      .catch((reason: unknown) => {
        if (!active) return;
        setError(
          reason instanceof ApiError
            ? reason.message
            : "Não foi possível carregar as conversas.",
        );
      })
      .finally(() => {
        if (active) setLoadingList(false);
      });

    return () => {
      active = false;
    };
  }, [fetchConversations]);

  useEffect(() => {
    if (!selectedId) {
      return;
    }

    let active = true;
    getConversation(projectId, selectedId)
      .then((result) => {
        if (active) {
          setConversation(result);
          setLoadedConversationId(selectedId);
        }
      })
      .catch((reason: unknown) => {
        if (!active) return;
        setError(
          reason instanceof ApiError
            ? reason.message
            : "Não foi possível carregar a conversa.",
        );
        setConversation(null);
      })
      .finally(() => {
        if (active) setLoadedConversationId(selectedId);
      });

    return () => {
      active = false;
    };
  }, [projectId, selectedId]);

  useEffect(() => {
    messagesRef.current?.scrollTo({
      top: messagesRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [conversation, sending]);

  const loadingConversation = Boolean(
    selectedId && loadedConversationId !== selectedId,
  );

  async function sendQuestion(event?: FormEvent<HTMLFormElement>) {
    event?.preventDefault();
    const text = question.trim();
    if (!text || sending) return;

    setSending(true);
    setError("");
    try {
      const result = await askQuestion(projectId, {
        question: text,
        conversation_id: selectedId || undefined,
      });
      setQuestion("");
      setSelectedId(result.conversation_id);
      try {
        setConversation(await getConversation(projectId, result.conversation_id));
        setLoadedConversationId(result.conversation_id);
      } catch {
        setError("A resposta foi recebida, mas não foi possível atualizar o histórico.");
      }
      void fetchConversations()
        .then(setConversations)
        .catch((reason: unknown) => {
          setError(
            reason instanceof ApiError
              ? reason.message
              : "Não foi possível atualizar a lista de conversas.",
          );
        });
    } catch (reason) {
      setQuestion(text);
      setError(
        reason instanceof ApiError
          ? reason.message
          : "Não foi possível enviar a pergunta.",
      );
    } finally {
      setSending(false);
    }
  }

  function handleComposerKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      void sendQuestion();
    }
  }

  return (
    <AppShell
      eyebrow="Projeto"
      projectId={projectId}
      projectName="Assistente de documentos"
      title="Assistente IA"
    >
      {error && (
        <div className="error-banner" role="alert" style={{ marginBottom: 13 }}>
          {error}
        </div>
      )}
      <section aria-label="Assistente de documentos" className="chat-layout">
        <aside className="chat-history">
          <div className="chat-history-head">
            <button
              className="button button-secondary"
              onClick={() => {
                setSelectedId("");
                setConversation(null);
                setLoadedConversationId("");
                setError("");
              }}
              type="button"
            >
              <MessageSquarePlus aria-hidden="true" size={15} />
              Nova conversa
            </button>
          </div>
          <div aria-label="Conversas anteriores" className="conversation-list">
            {loadingList ? (
              <div className="status-detail">Carregando conversas...</div>
            ) : conversations.length ? (
              conversations.map((item) => (
                <button
                  aria-current={selectedId === item.id ? "page" : undefined}
                  className={`conversation-link ${selectedId === item.id ? "conversation-link-active" : ""}`}
                  key={item.id}
                  onClick={() => {
                    setError("");
                    setSelectedId(item.id);
                  }}
                  type="button"
                >
                  <strong>{item.title || "Nova conversa"}</strong>
                  <span>{formatDate(item.updated_at)}</span>
                </button>
              ))
            ) : (
              <div className="status-detail" style={{ padding: 8 }}>
                Suas conversas aparecerão aqui.
              </div>
            )}
          </div>
        </aside>

        <div className="chat-main">
          <header className="chat-toolbar">
            <div>
              <strong>{conversation?.title || "Consulta de documentos"}</strong>
              <span>Respostas baseadas nos documentos indexados deste projeto</span>
            </div>
            <span className="status-detail">
              <Sparkles aria-hidden="true" size={13} />
              Fontes incluídas
            </span>
          </header>

          <div className="chat-messages" ref={messagesRef}>
            {loadingConversation ? (
              <div className="chat-empty">
                <span className="empty-icon">
                  <Bot aria-hidden="true" size={22} />
                </span>
                <p>Carregando conversa...</p>
              </div>
            ) : conversation?.messages.length ? (
              conversation.messages.map((message) => (
                <article
                  className={`message-row ${message.role === "user" ? "message-row-user" : ""}`}
                  key={message.id}
                >
                  <span
                    className={`message-avatar ${message.role === "user" ? "message-avatar-user" : ""}`}
                  >
                    {message.role === "user" ? (
                      <UserRound aria-hidden="true" size={15} />
                    ) : (
                      <Bot aria-hidden="true" size={15} />
                    )}
                  </span>
                  <div className="message-content">
                    <div
                      className={`message-bubble ${message.role === "user" ? "message-bubble-user" : ""}`}
                    >
                      {message.content}
                    </div>
                    <time className="message-time" dateTime={message.created_at}>
                      {new Intl.DateTimeFormat("pt-BR", {
                        hour: "2-digit",
                        minute: "2-digit",
                      }).format(new Date(message.created_at))}
                    </time>
                    {message.sources.length > 0 && (
                      <div className="source-grid" aria-label="Fontes citadas">
                        {message.sources.map((source, index) => (
                          <article
                            className="source-card"
                            key={`${source.chunk_id}-${index}`}
                          >
                            <div className="source-card-top">
                              <span className="source-label">
                                Fonte {index + 1}
                              </span>
                              <span className="source-meta">
                                p. {source.page_number} · Rev. {source.revision_number}
                              </span>
                            </div>
                            <p>{source.content}</p>
                            <a
                              href={documentDownloadUrl(
                                source.document_id,
                                source.revision_id,
                              )}
                              rel="noreferrer"
                              target="_blank"
                            >
                              <FileText aria-hidden="true" size={12} />
                              {source.document_name}
                            </a>
                          </article>
                        ))}
                      </div>
                    )}
                  </div>
                </article>
              ))
            ) : (
              <div className="chat-empty">
                <span className="empty-icon">
                  <Bot aria-hidden="true" size={22} />
                </span>
                <h2>O que você precisa encontrar?</h2>
                <p>
                  Pergunte sobre requisitos, especificações ou informações
                  presentes nos documentos deste projeto. As respostas exibem
                  referências para facilitar a conferência.
                </p>
              </div>
            )}
            {sending && (
              <div className="message-row" aria-live="polite">
                <span className="message-avatar">
                  <Bot aria-hidden="true" size={15} />
                </span>
                <div className="message-content">
                  <div className="message-bubble">Consultando os documentos...</div>
                </div>
              </div>
            )}
          </div>

          <form className="chat-composer" onSubmit={sendQuestion}>
            <div className="composer-box">
              <textarea
                aria-label="Sua pergunta"
                disabled={sending}
                onChange={(event) => setQuestion(event.target.value)}
                onKeyDown={handleComposerKeyDown}
                placeholder="Pergunte sobre documentos do projeto..."
                rows={1}
                value={question}
              />
              <button
                aria-label="Enviar pergunta"
                className="send-button"
                disabled={sending || !question.trim()}
                type="submit"
              >
                <ArrowUp aria-hidden="true" size={17} />
              </button>
            </div>
            <p className="composer-hint">
              Enter para enviar · Shift + Enter para nova linha
            </p>
          </form>
        </div>
      </section>
    </AppShell>
  );
}
