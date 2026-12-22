"use client";

import {
  ArrowUpRight,
  FileStack,
  FolderKanban,
  Plus,
  Sparkles,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/AppShell";
import { ProjectForm } from "@/components/ProjectForm";
import { ApiError, formatDate, listDocuments, listProjects } from "@/lib/api";
import type { Document, Project } from "@/lib/types";

type DashboardData = {
  projects: Project[];
  documents: Document[];
};

export default function Home() {
  const [data, setData] = useState<DashboardData>({ projects: [], documents: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showForm, setShowForm] = useState(false);

  const fetchDashboard = useCallback(async () => {
    const projects = await listProjects();
    const documentGroups = await Promise.all(
      projects.map((project) => listDocuments(project.id)),
    );
    return { projects, documents: documentGroups.flat() };
  }, []);

  useEffect(() => {
    let active = true;
    fetchDashboard()
      .then((result) => {
        if (active) setData(result);
      })
      .catch((reason: unknown) => {
        if (!active) return;
        setError(
          reason instanceof ApiError
            ? reason.message
            : "Não foi possível carregar os dados do workspace.",
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [fetchDashboard]);

  async function refreshDashboard() {
    setLoading(true);
    setError("");
    try {
      setData(await fetchDashboard());
    } catch (reason) {
      setError(
        reason instanceof ApiError
          ? reason.message
          : "Não foi possível carregar os dados do workspace.",
      );
    } finally {
      setLoading(false);
    }
  }

  const processingCount = data.documents.reduce(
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
          onClick={() => setShowForm(true)}
          type="button"
        >
          <Plus aria-hidden="true" size={16} />
          Novo projeto
        </button>
      }
      title="Visão geral"
    >
      <section className="page-heading">
        <div>
          <span className="eyebrow">WORKSPACE DE ENGENHARIA</span>
          <h1>Bom dia, equipe.</h1>
          <p>
          Acompanhe seus projetos, documentos técnicos e revisões em um só
          lugar.
          </p>
        </div>
        <span className="status-detail">
          <Sparkles aria-hidden="true" size={14} />
          Seus dados permanecem no ambiente local
        </span>
      </section>

      <section aria-label="Resumo do workspace" className="stat-grid">
        <article className="stat-card">
          <span className="stat-icon">
          <FolderKanban aria-hidden="true" size={19} />
          </span>
          <span>
          <strong className="stat-value">{loading ? "—" : data.projects.length}</strong>
          <span className="stat-label">Projetos no workspace</span>
          </span>
        </article>
        <article className="stat-card">
          <span className="stat-icon green">
          <FileStack aria-hidden="true" size={19} />
          </span>
          <span>
          <strong className="stat-value">{loading ? "—" : data.documents.length}</strong>
          <span className="stat-label">Documentos técnicos</span>
          </span>
        </article>
        <article className="stat-card">
          <span className="stat-icon orange">
          <Sparkles aria-hidden="true" size={19} />
          </span>
          <span>
          <strong className="stat-value">{loading ? "—" : processingCount}</strong>
          <span className="stat-label">Revisões em processamento</span>
          </span>
        </article>
      </section>

      {error && (
        <div className="error-banner" role="alert">
          <span>{error}</span>
          <button
          className="button button-quiet"
          onClick={() => {
            setLoading(true);
            setError("");
            void refreshDashboard();
          }}
          type="button"
          >
          Tentar novamente
          </button>
        </div>
      )}

      <section>
        <div className="section-heading">
          <div>
          <h2>Projetos recentes</h2>
          <p>Abra um projeto para acessar seus documentos e ferramentas.</p>
          </div>
          {!loading && data.projects.length > 0 && (
          <button
            className="button button-quiet"
            onClick={() => setShowForm(true)}
            type="button"
          >
            <Plus aria-hidden="true" size={14} />
            Criar projeto
          </button>
          )}
        </div>

        {loading ? (
          <div aria-label="Carregando projetos" className="project-grid">
          <div className="skeleton" />
          <div className="skeleton" />
          </div>
        ) : data.projects.length ? (
          <div className="project-grid">
          {data.projects.map((project) => {
            const documentCount = data.documents.filter(
              (document) => document.project_id === project.id,
            ).length;
            return (
              <Link
                className="project-card"
                href={`/projects/${project.id}`}
                key={project.id}
              >
                <div className="project-card-top">
                  <span className="project-icon">
                    <FolderKanban aria-hidden="true" size={19} />
                  </span>
                  <span className="project-code">{project.code}</span>
                </div>
                <h3>{project.name}</h3>
                <p>{project.description || project.area || "Sem descrição informada."}</p>
                <div className="project-card-footer">
                  <FileStack aria-hidden="true" size={13} />
                  {documentCount} {documentCount === 1 ? "documento" : "documentos"}
                  <span>·</span>
                  Atualizado {formatDate(project.updated_at)}
                  <ArrowUpRight aria-hidden="true" size={13} />
                </div>
              </Link>
            );
          })}
          </div>
        ) : (
          !error && (
          <div className="empty-state">
            <span className="empty-icon">
              <FolderKanban aria-hidden="true" size={22} />
            </span>
            <h3>Seu workspace está pronto</h3>
            <p>
              Crie o primeiro projeto para organizar documentos, acompanhar
              revisões e consultar informações técnicas.
            </p>
            <button
              className="button button-primary"
              onClick={() => setShowForm(true)}
              type="button"
            >
              <Plus aria-hidden="true" size={15} />
              Criar primeiro projeto
            </button>
          </div>
          )
        )}
      </section>

      {showForm && (
        <ProjectForm
          onClose={() => setShowForm(false)}
          onSaved={(project) => {
            setShowForm(false);
            setData((current) => ({
              ...current,
              projects: [project, ...current.projects],
            }));
          }}
        />
      )}
    </AppShell>
  );
}
