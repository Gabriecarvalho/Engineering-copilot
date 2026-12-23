"use client";

import {
  ArrowLeftRight,
  FileStack,
  GitCompareArrows,
  LoaderCircle,
  Search,
} from "lucide-react";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { AppShell } from "@/components/AppShell";
import {
  ApiError,
  compareRevisions,
  listDocuments,
} from "@/lib/api";
import type {
  Document,
  DocumentRevision,
  RevisionChange,
  RevisionComparison,
} from "@/lib/types";

const categoryLabels: Record<RevisionChange["category"], string> = {
  REQUIREMENT: "Requisito",
  SPECIFICATION: "Especificação",
  NUMERIC_VALUE: "Valor numérico",
  DEADLINE: "Prazo",
  RESPONSIBILITY: "Responsabilidade",
  OTHER: "Outro",
};

const changeLabels: Record<RevisionChange["change_type"], string> = {
  ADDED: "Adicionado",
  REMOVED: "Removido",
  MODIFIED: "Modificado",
};

export default function ComparePage() {
  const { projectId } = useParams<{ projectId: string }>();
  const [documents, setDocuments] = useState<Document[]>([]);
  const [documentId, setDocumentId] = useState("");
  const [oldRevisionId, setOldRevisionId] = useState("");
  const [newRevisionId, setNewRevisionId] = useState("");
  const [comparison, setComparison] = useState<RevisionComparison | null>(null);
  const [loadingDocuments, setLoadingDocuments] = useState(true);
  const [comparing, setComparing] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    listDocuments(projectId)
      .then((result) => {
        if (!active) return;
        setDocuments(result);
        const comparable = result.find((document) => document.revisions.length > 1);
        const initialDocument = comparable ?? result[0];
        setDocumentId(initialDocument?.id ?? "");
        if (initialDocument) {
          const revisions = [...initialDocument.revisions].sort((a, b) =>
            a.created_at.localeCompare(b.created_at),
          );
          setOldRevisionId(revisions[0]?.id ?? "");
          setNewRevisionId(revisions[revisions.length - 1]?.id ?? "");
        }
      })
      .catch((reason: unknown) => {
        if (!active) return;
        setError(
          reason instanceof ApiError
            ? reason.message
            : "Não foi possível carregar os documentos.",
        );
      })
      .finally(() => {
        if (active) setLoadingDocuments(false);
      });

    return () => {
      active = false;
    };
  }, [projectId]);

  const selectedDocument = documents.find((document) => document.id === documentId);
  const revisions = useMemo(
    () =>
      [...(selectedDocument?.revisions ?? [])].sort((a, b) =>
        a.created_at.localeCompare(b.created_at),
      ),
    [selectedDocument],
  );
  const canCompare =
    Boolean(documentId && oldRevisionId && newRevisionId) &&
    oldRevisionId !== newRevisionId;

  function changeDocument(nextId: string) {
    setDocumentId(nextId);
    setComparison(null);
    const document = documents.find((item) => item.id === nextId);
    const ordered = [...(document?.revisions ?? [])].sort((a, b) =>
      a.created_at.localeCompare(b.created_at),
    );
    setOldRevisionId(ordered[0]?.id ?? "");
    setNewRevisionId(ordered[ordered.length - 1]?.id ?? "");
  }

  async function runComparison() {
    if (!canCompare) return;
    setError("");
    setComparing(true);
    setComparison(null);
    try {
      const result = await compareRevisions(
        projectId,
        documentId,
        oldRevisionId,
        newRevisionId,
      );
      setComparison(result);
    } catch (reason) {
      setError(
        reason instanceof ApiError
          ? reason.message
          : "Não foi possível comparar as revisões.",
      );
    } finally {
      setComparing(false);
    }
  }

  return (
    <AppShell
      eyebrow="Projeto"
      projectId={projectId}
      projectName="Comparação de revisões"
      title="Comparar revisões"
    >
      <section className="page-heading">
        <div>
          <span className="eyebrow">CONTROLE DE ALTERAÇÕES</span>
          <h1>Compare revisões</h1>
          <p>
            Selecione duas versões de um documento para identificar requisitos,
            valores e especificações alterados.
          </p>
        </div>
      </section>

      <section aria-label="Selecionar revisões para comparação" className="compare-controls">
        <label className="field-label">
          Documento
          <select
            className="select-control"
            disabled={loadingDocuments || documents.length === 0}
            onChange={(event) => changeDocument(event.target.value)}
            value={documentId}
          >
            {documents.length === 0 && <option value="">Nenhum documento</option>}
            {documents.map((document) => (
              <option key={document.id} value={document.id}>
                {document.name}
              </option>
            ))}
          </select>
        </label>

        <RevisionSelect
          label="Revisão anterior"
          onChange={(value) => {
            setOldRevisionId(value);
            setComparison(null);
          }}
          revisions={revisions}
          value={oldRevisionId}
        />
        <RevisionSelect
          label="Revisão mais recente"
          onChange={(value) => {
            setNewRevisionId(value);
            setComparison(null);
          }}
          revisions={revisions}
          value={newRevisionId}
        />
        <button
          className="button button-primary"
          disabled={!canCompare || comparing}
          onClick={() => void runComparison()}
          type="button"
        >
          {comparing ? (
            <LoaderCircle aria-hidden="true" size={15} />
          ) : (
            <GitCompareArrows aria-hidden="true" size={15} />
          )}
          {comparing ? "Comparando..." : "Comparar"}
        </button>
      </section>

      {error && (
        <div className="error-banner" role="alert" style={{ marginTop: 13 }}>
          {error}
        </div>
      )}

      {!loadingDocuments && documents.length === 0 && !error && (
        <div className="empty-state" style={{ marginTop: 16 }}>
          <span className="empty-icon">
            <FileStack aria-hidden="true" size={22} />
          </span>
          <h3>Nenhum documento para comparar</h3>
          <p>Adicione documentos ao projeto antes de comparar revisões.</p>
        </div>
      )}

      {selectedDocument && revisions.length < 2 && !loadingDocuments && (
        <div className="warning-banner" role="status" style={{ marginTop: 13 }}>
          Este documento precisa de pelo menos duas revisões para gerar uma comparação.
        </div>
      )}

      {comparing && (
        <div className="empty-state" aria-live="polite" style={{ marginTop: 16 }}>
          <span className="empty-icon">
            <LoaderCircle aria-hidden="true" size={22} />
          </span>
          <h3>Comparando conteúdo</h3>
          <p>Aguarde enquanto as revisões são analisadas.</p>
        </div>
      )}

      {comparison && !comparing && (
        <>
          <section className="compare-summary">
            <Search aria-hidden="true" size={17} />
            <div>
              <strong>
                {comparison.changes.length}{" "}
                {comparison.changes.length === 1
                  ? "alteração identificada"
                  : "alterações identificadas"}
              </strong>
              <p>{comparison.summary}</p>
            </div>
          </section>

          {comparison.changes.length ? (
            <section aria-label="Alterações identificadas" className="change-list">
              {comparison.changes.map((change, index) => (
                <ChangeCard change={change} index={index} key={change.change_id} />
              ))}
            </section>
          ) : (
            <div className="empty-state">
              <span className="empty-icon">
                <ArrowLeftRight aria-hidden="true" size={22} />
              </span>
              <h3>Nenhuma alteração listada</h3>
              <p>A comparação foi concluída sem diferenças detalhadas.</p>
            </div>
          )}
        </>
      )}
    </AppShell>
  );
}

function RevisionSelect({
  label,
  revisions,
  value,
  onChange,
}: {
  label: string;
  revisions: DocumentRevision[];
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="field-label">
      {label}
      <select
        className="select-control"
        disabled={revisions.length === 0}
        onChange={(event) => onChange(event.target.value)}
        value={value}
      >
        {revisions.map((revision) => (
          <option key={revision.id} value={revision.id}>
            Rev. {revision.revision_number} ·{" "}
            {new Date(revision.created_at).toLocaleDateString("pt-BR")}
          </option>
        ))}
      </select>
    </label>
  );
}

function ChangeCard({ change, index }: { change: RevisionChange; index: number }) {
  const typeClass = `change-type-${change.change_type.toLowerCase()}`;
  const oldPages = change.old_pages.length
    ? `p. ${change.old_pages.join(", ")}`
    : "Sem página";
  const newPages = change.new_pages.length
    ? `p. ${change.new_pages.join(", ")}`
    : "Sem página";

  return (
    <article className="change-card">
      <header className="change-heading">
        <div className="change-heading-left">
          <span className="change-number">#{String(index + 1).padStart(2, "0")}</span>
          <span className={`change-type ${typeClass}`}>
            {changeLabels[change.change_type]}
          </span>
        </div>
        <span className="change-category">{categoryLabels[change.category]}</span>
      </header>
      <p className="change-summary">{change.summary}</p>
      <div className="change-pair">
        <div className="change-side change-side-old">
          <div className="change-side-label">
            <span>Anterior</span>
            <span>{oldPages}</span>
          </div>
          <pre>{change.old_text || "—"}</pre>
        </div>
        <div className="change-side change-side-new">
          <div className="change-side-label">
            <span>Mais recente</span>
            <span>{newPages}</span>
          </div>
          <pre>{change.new_text || "—"}</pre>
        </div>
      </div>
    </article>
  );
}
