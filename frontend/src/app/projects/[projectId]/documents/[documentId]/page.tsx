"use client";

import {
  ArrowDownToLine,
  ArrowLeft,
  GitCompareArrows,
  RefreshCw,
  Upload,
} from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import {
  ApiError,
  documentDownloadUrl,
  formatDate,
  getDocument,
  uploadRevision,
} from "@/lib/api";
import type { Document } from "@/lib/types";

export default function DocumentPage() {
  const { projectId, documentId } = useParams<{
    projectId: string;
    documentId: string;
  }>();
  const [document, setDocument] = useState<Document | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [uploadOpen, setUploadOpen] = useState(false);

  const fetchDocument = useCallback(() => getDocument(documentId), [documentId]);

  useEffect(() => {
    let active = true;
    fetchDocument()
      .then((result) => {
        if (active) setDocument(result);
      })
      .catch((reason: unknown) => {
        if (!active) return;
        setError(
          reason instanceof ApiError
            ? reason.message
            : "Não foi possível carregar o documento.",
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [fetchDocument]);

  async function refreshDocument() {
    setLoading(true);
    setError("");
    try {
      setDocument(await fetchDocument());
    } catch (reason) {
      setError(
        reason instanceof ApiError
          ? reason.message
          : "Não foi possível carregar o documento.",
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <AppShell
      actions={
        document && (
          <button
            className="button button-primary"
            onClick={() => setUploadOpen(true)}
            type="button"
          >
            <Upload aria-hidden="true" size={15} />
            Enviar revisão
          </button>
        )
      }
      eyebrow="Documentos"
      projectId={projectId}
      projectName={document?.name}
      title={document?.name ?? "Documento"}
    >
      <Link
        className="status-detail"
        href={`/projects/${projectId}`}
        style={{ marginBottom: 22 }}
      >
        <ArrowLeft aria-hidden="true" size={14} />
        Voltar ao projeto
      </Link>

      {error && (
        <div className="error-banner" role="alert">
          <span>{error}</span>
          <button
            className="button button-quiet"
            onClick={() => void refreshDocument()}
            type="button"
          >
            Tentar novamente
          </button>
        </div>
      )}

      <section className="page-heading">
        <div>
          <span className="eyebrow">{document?.document_type ?? "DOCUMENTO TÉCNICO"}</span>
          <h1>{document?.name ?? (loading ? "Carregando documento..." : "Documento")}</h1>
          <p>
            {document?.description ||
              "Consulte o estado de processamento e acesse cada revisão do documento."}
          </p>
        </div>
        <button
          aria-label="Atualizar documento"
          className="icon-button"
          disabled={loading}
          onClick={() => void refreshDocument()}
          title="Atualizar"
          type="button"
        >
          <RefreshCw aria-hidden="true" size={16} />
        </button>
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Histórico de revisões</h2>
            <p>
              {document
                ? `${document.revisions.length} ${
                    document.revisions.length === 1 ? "revisão registrada" : "revisões registradas"
                  }`
                : "Versões carregadas do projeto"}
            </p>
          </div>
          {document && document.revisions.length > 1 && (
            <Link
              className="button button-quiet"
              href={`/projects/${projectId}/compare`}
            >
              <GitCompareArrows aria-hidden="true" size={14} />
              Comparar revisões
            </Link>
          )}
        </div>

        {loading ? (
          <div className="skeleton" aria-label="Carregando revisões" />
        ) : document?.revisions.length ? (
          <div className="revision-table">
            {[...document.revisions]
              .sort((first, second) => first.created_at.localeCompare(second.created_at))
              .map((revision, index) => (
                <article className="revision-row" key={revision.id}>
                  <div>
                    <strong>Revisão {revision.revision_number}</strong>
                    <span>{revision.original_filename}</span>
                  </div>
                  <div>
                    <span>Enviada em</span>
                    <strong>{formatDate(revision.created_at)}</strong>
                  </div>
                  <div>
                    <span>Processamento</span>
                    <StatusBadge status={revision.processing_status} />
                  </div>
                  <div>
                    <StatusBadge status={revision.indexing_status} />
                    <a
                      aria-label={`Baixar revisão ${revision.revision_number}`}
                      className="button button-quiet"
                      href={documentDownloadUrl(document.id, revision.id)}
                      style={{ marginTop: 7 }}
                    >
                      <ArrowDownToLine aria-hidden="true" size={14} />
                      PDF
                    </a>
                  </div>
                  {(revision.processing_error || revision.indexing_error) && (
                    <div className="error-banner" role="alert" style={{ gridColumn: "1 / -1" }}>
                      {revision.processing_error || revision.indexing_error}
                    </div>
                  )}
                  {index === document.revisions.length - 1 &&
                    revision.processing_status === "COMPLETED" &&
                    revision.indexing_status === "COMPLETED" && (
                      <span className="status-detail" style={{ gridColumn: "1 / -1" }}>
                        PDF pronto para consulta no assistente.
                      </span>
                    )}
                </article>
              ))}
          </div>
        ) : (
          !error && (
            <div className="empty-state">
              <span className="empty-icon">
                <Upload aria-hidden="true" size={21} />
              </span>
              <h3>Nenhuma revisão enviada</h3>
              <p>Adicione um PDF para iniciar o processamento deste documento.</p>
              <button
                className="button button-primary"
                onClick={() => setUploadOpen(true)}
                type="button"
              >
                Enviar primeira revisão
              </button>
            </div>
          )
        )}
      </section>

      {uploadOpen && document && (
        <RevisionUploadDialog
          documentId={document.id}
          onClose={() => setUploadOpen(false)}
          onUploaded={(updatedDocument) => {
            setDocument(updatedDocument);
            setUploadOpen(false);
          }}
        />
      )}
    </AppShell>
  );
}

function RevisionUploadDialog({
  documentId,
  onClose,
  onUploaded,
}: {
  documentId: string;
  onClose: () => void;
  onUploaded: (document: Document) => void;
}) {
  const [file, setFile] = useState<File | null>(null);
  const [revision, setRevision] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file) {
      setError("Selecione um arquivo PDF.");
      return;
    }
    setError("");
    setSaving(true);
    try {
      onUploaded(await uploadRevision(documentId, file, revision.trim()));
    } catch (reason) {
      setError(
        reason instanceof ApiError
          ? reason.message
          : "Não foi possível enviar a revisão.",
      );
    } finally {
      setSaving(false);
    }
  }

  return (
    <div
      className="modal-backdrop"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !saving) onClose();
      }}
    >
      <section
        aria-labelledby="revision-upload-title"
        aria-modal="true"
        className="modal-card"
        role="dialog"
      >
        <div className="modal-heading">
          <div>
            <span className="eyebrow">NOVA VERSÃO</span>
            <h2 id="revision-upload-title">Enviar revisão</h2>
          </div>
          <button
            aria-label="Fechar"
            className="icon-button"
            disabled={saving}
            onClick={onClose}
            type="button"
          >
            ×
          </button>
        </div>
        <p className="modal-intro">
          Envie um novo PDF e informe a identificação desta versão.
        </p>
        <form className="form-stack" onSubmit={submit}>
          <label>
            Arquivo PDF
            <input
              accept=".pdf,application/pdf"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
              required
              type="file"
            />
          </label>
          <label>
            Identificação da revisão
            <input
              maxLength={100}
              onChange={(event) => setRevision(event.target.value)}
              placeholder="Ex.: Rev. B"
              required
              value={revision}
            />
          </label>
          {error && <p className="form-error" role="alert">{error}</p>}
          <div className="modal-footer">
            <button
              className="button button-secondary"
              disabled={saving}
              onClick={onClose}
              type="button"
            >
              Cancelar
            </button>
            <button className="button button-primary" disabled={saving} type="submit">
              {saving ? "Enviando..." : "Enviar revisão"}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}
