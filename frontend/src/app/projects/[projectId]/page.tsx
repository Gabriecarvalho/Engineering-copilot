"use client";

import {
  ArrowUpRight,
  FilePlus2,
  FileStack,
  Files,
  FolderKanban,
  MessageSquareText,
  Pencil,
  RefreshCw,
  Upload,
} from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/AppShell";
import { ProjectForm } from "@/components/ProjectForm";
import { StatusBadge } from "@/components/StatusBadge";
import {
  ApiError,
  formatDate,
  listDocuments,
  getProject,
  uploadDocument,
} from "@/lib/api";
import type { Document, Project } from "@/lib/types";

export default function ProjectPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const [project, setProject] = useState<Project | null>(null);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [uploadOpen, setUploadOpen] = useState(false);
  const [editOpen, setEditOpen] = useState(false);

  const fetchProject = useCallback(
    () =>
      Promise.all([getProject(projectId), listDocuments(projectId)]),
    [projectId],
  );

  useEffect(() => {
    let active = true;
    fetchProject()
      .then(([projectResult, documentsResult]) => {
        if (!active) return;
        setProject(projectResult);
        setDocuments(documentsResult);
      })
      .catch((reason: unknown) => {
        if (!active) return;
        setError(
          reason instanceof ApiError
            ? reason.message
            : "Não foi possível carregar o projeto.",
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [fetchProject]);

  async function refreshProject() {
    setLoading(true);
    setError("");
    try {
      const [projectResult, documentsResult] = await fetchProject();
      setProject(projectResult);
      setDocuments(documentsResult);
    } catch (reason) {
      setError(
        reason instanceof ApiError
          ? reason.message
          : "Não foi possível carregar o projeto.",
      );
    } finally {
      setLoading(false);
    }
  }

  const revisionCount = documents.reduce(
    (count, document) => count + document.revisions.length,
    0,
  );
  const processingCount = documents.reduce(
    (count, document) =>
      count +
      document.revisions.filter(
        (revision) =>
          revision.processing_status === "PROCESSING" ||
          revision.indexing_status === "PROCESSING",
      ).length,
    0,
  );

  return (
    <AppShell
      actions={
        <button
          className="button button-primary"
          onClick={() => setUploadOpen(true)}
          type="button"
        >
          <Upload aria-hidden="true" size={15} />
          Adicionar documento
        </button>
      }
      eyebrow="Projetos"
      projectId={projectId}
      projectName={project?.name}
      title={project?.name ?? "Projeto"}
    >
      {error && (
        <div className="error-banner" role="alert">
          <span>{error}</span>
          <button
            className="button button-quiet"
            onClick={() => void refreshProject()}
            type="button"
          >
            Tentar novamente
          </button>
        </div>
      )}

      <section className="page-heading">
        <div>
          <span className="eyebrow">{project?.code ?? "PROJETO"}</span>
          <h1>{project?.name ?? (loading ? "Carregando projeto..." : "Projeto")}</h1>
          <p>
            {project?.description ||
              project?.area ||
              "Organize e consulte documentos, revisões e informações do projeto."}
          </p>
        </div>
        <div className="page-heading-actions">
          <button
            className="button button-quiet"
            disabled={!project}
            onClick={() => setEditOpen(true)}
            type="button"
          >
            <Pencil aria-hidden="true" size={14} />
            Editar projeto
          </button>
          <button
            aria-label="Atualizar projeto"
            className="icon-button"
            disabled={loading}
            onClick={() => void refreshProject()}
            title="Atualizar"
            type="button"
          >
            <RefreshCw aria-hidden="true" size={16} />
          </button>
        </div>
      </section>

      <section aria-label="Resumo do projeto" className="detail-grid">
        <div className="detail-tile">
          <span>Documentos</span>
          <strong>{loading ? "—" : documents.length}</strong>
        </div>
        <div className="detail-tile">
          <span>Revisões</span>
          <strong>{loading ? "—" : revisionCount}</strong>
        </div>
        <div className="detail-tile">
          <span>Em processamento</span>
          <strong>{loading ? "—" : processingCount}</strong>
        </div>
      </section>

      <div className="two-column">
        <section>
          <div className="section-heading">
            <div>
              <h2>Documentos do projeto</h2>
              <p>PDFs e respectivas revisões para consulta.</p>
            </div>
            <button
              className="button button-quiet"
              onClick={() => setUploadOpen(true)}
              type="button"
            >
              <FilePlus2 aria-hidden="true" size={14} />
              Enviar PDF
            </button>
          </div>

          {loading ? (
            <div className="document-list" aria-label="Carregando documentos">
              <div className="skeleton" />
            </div>
          ) : documents.length ? (
            <div className="document-list">
              {documents.map((document) => {
                const orderedRevisions = [...document.revisions].sort((first, second) =>
                  first.created_at.localeCompare(second.created_at),
                );
                const latest = orderedRevisions[orderedRevisions.length - 1];
                return (
                  <Link
                    className="document-card"
                    href={`/projects/${projectId}/documents/${document.id}`}
                    key={document.id}
                  >
                    <span className="file-icon">
                      <Files aria-hidden="true" size={19} />
                    </span>
                    <span className="document-main">
                      <strong>{document.name}</strong>
                      <span>
                        {document.revisions.length}{" "}
                        {document.revisions.length === 1 ? "revisão" : "revisões"}
                        {latest
                          ? ` · Atualizado ${formatDate(latest.created_at)}`
                          : ""}
                      </span>
                    </span>
                    {latest ? (
                      <StatusBadge status={latest.indexing_status} />
                    ) : (
                      <span className="status-badge status-pending">Sem revisão</span>
                    )}
                    <ArrowUpRight aria-hidden="true" size={15} />
                  </Link>
                );
              })}
            </div>
          ) : (
            !error && (
              <div className="empty-state">
                <span className="empty-icon">
                  <FileStack aria-hidden="true" size={22} />
                </span>
                <h3>Nenhum documento ainda</h3>
                <p>
                  Envie um PDF técnico para iniciar o processamento e habilitar
                  consultas com fontes.
                </p>
                <button
                  className="button button-primary"
                  onClick={() => setUploadOpen(true)}
                  type="button"
                >
                  <Upload aria-hidden="true" size={15} />
                  Enviar primeiro PDF
                </button>
              </div>
            )
          )}
        </section>

        <aside className="panel">
          <div className="panel-heading">
            <div>
              <h2>Ferramentas do projeto</h2>
              <p>Acesse os recursos do Engineering Copilot.</p>
            </div>
          </div>
          <div className="document-list">
            <Link className="document-card" href={`/projects/${projectId}/chat`}>
              <span className="project-icon">
                <MessageSquareText aria-hidden="true" size={18} />
              </span>
              <span className="document-main">
                <strong>Assistente de documentos</strong>
                <span>Consulte os PDFs com referências às fontes.</span>
              </span>
              <ArrowUpRight aria-hidden="true" size={15} />
            </Link>
            <Link className="document-card" href={`/projects/${projectId}/compare`}>
              <span className="project-icon">
                <FolderKanban aria-hidden="true" size={18} />
              </span>
              <span className="document-main">
                <strong>Comparar revisões</strong>
                <span>Identifique alterações entre versões.</span>
              </span>
              <ArrowUpRight aria-hidden="true" size={15} />
            </Link>
          </div>
          <div className="warning-banner" style={{ marginTop: 14 }}>
            <span>
              A API ainda não tem autenticação. Utilize apenas com dados
              autorizados no ambiente local.
            </span>
          </div>
        </aside>
      </div>

      {uploadOpen && project && (
        <UploadDocumentDialog
          onClose={() => setUploadOpen(false)}
          onUploaded={(document) => {
            setDocuments((current) => [
              document,
              ...current.filter((item) => item.id !== document.id),
            ]);
            setUploadOpen(false);
          }}
          projectId={project.id}
        />
      )}
      {editOpen && project && (
        <ProjectForm
          onClose={() => setEditOpen(false)}
          onSaved={(updatedProject) => {
            setProject(updatedProject);
            setEditOpen(false);
          }}
          project={project}
        />
      )}
    </AppShell>
  );
}

function UploadDocumentDialog({
  projectId,
  onClose,
  onUploaded,
}: {
  projectId: string;
  onClose: () => void;
  onUploaded: (document: Document) => void;
}) {
  const [file, setFile] = useState<File | null>(null);
  const [name, setName] = useState("");
  const [revision, setRevision] = useState("1");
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
      const document = await uploadDocument(
        projectId,
        file,
        name.trim() || file.name.replace(/\.pdf$/i, ""),
        revision.trim(),
      );
      onUploaded(document);
    } catch (reason) {
      setError(
        reason instanceof ApiError
          ? reason.message
          : "Não foi possível enviar o documento.",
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
        aria-labelledby="upload-title"
        aria-modal="true"
        className="modal-card"
        role="dialog"
      >
        <div className="modal-heading">
          <div>
            <span className="eyebrow">DOCUMENTOS DO PROJETO</span>
            <h2 id="upload-title">Enviar documento</h2>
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
          Envie um PDF para processamento e consulta neste projeto.
        </p>
        <form className="form-stack" onSubmit={submit}>
          <label>
            Arquivo PDF
            <input
              accept=".pdf,application/pdf"
              onChange={(event) => {
                const selectedFile = event.target.files?.[0] ?? null;
                setFile(selectedFile);
                if (selectedFile) {
                  setName(selectedFile.name.replace(/\.pdf$/i, ""));
                }
              }}
              required
              type="file"
            />
          </label>
          <label>
            Nome do documento
            <input
              maxLength={200}
              onChange={(event) => setName(event.target.value)}
              placeholder="Ex.: Especificação de processo"
              value={name}
            />
          </label>
          <label>
            Identificação da revisão
            <input
              maxLength={100}
              onChange={(event) => setRevision(event.target.value)}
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
              <Upload aria-hidden="true" size={14} />
              {saving ? "Enviando..." : "Enviar documento"}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}
