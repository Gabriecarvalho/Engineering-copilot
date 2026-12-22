"use client";

import { useState } from "react";

import { ApiError, createProject, updateProject } from "@/lib/api";
import type { Project } from "@/lib/types";

export function ProjectForm({
  project,
  onClose,
  onSaved,
}: {
  project?: Project;
  onClose: () => void;
  onSaved: (project: Project) => void;
}) {
  const [name, setName] = useState(project?.name ?? "");
  const [code, setCode] = useState(project?.code ?? "");
  const [area, setArea] = useState(project?.area ?? "");
  const [description, setDescription] = useState(project?.description ?? "");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSaving(true);
    try {
      const savedProject = project
        ? await updateProject(project.id, {
            name: name.trim(),
            area: area.trim() || null,
            description: description.trim() || null,
          })
        : await createProject({
            name: name.trim(),
            code: code.trim().toUpperCase(),
            area: area.trim() || undefined,
            description: description.trim() || undefined,
          });
      onSaved(savedProject);
    } catch (reason) {
      setError(
        reason instanceof ApiError
          ? reason.message
          : "Não foi possível salvar o projeto.",
      );
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="modal-backdrop" onMouseDown={(event) => {
      if (event.target === event.currentTarget) onClose();
    }}>
      <section aria-labelledby="project-form-title" aria-modal="true" className="modal-card" role="dialog">
        <div className="modal-heading">
          <div>
            <span className="eyebrow">{project ? "WORKSPACE" : "NOVO WORKSPACE"}</span>
            <h2 id="project-form-title">{project ? "Editar projeto" : "Criar projeto"}</h2>
          </div>
          <button aria-label="Fechar" className="icon-button" onClick={onClose} type="button">×</button>
        </div>
        <p className="modal-intro">Organize documentos, revisões e conversas em um espaço de trabalho.</p>
        <form className="form-stack" onSubmit={submit}>
          <label>
            Nome do projeto
            <input autoFocus maxLength={200} onChange={(event) => setName(event.target.value)} placeholder="Ex.: Expansão da planta industrial" required value={name} />
          </label>
          <div className="form-grid">
            <label>
              Código
              <input
                disabled={Boolean(project)}
                maxLength={64}
                onChange={(event) => setCode(event.target.value)}
                placeholder="NR-PROJETO-01"
                required={!project}
                value={code}
              />
            </label>
            <label>
              Área
              <input maxLength={100} onChange={(event) => setArea(event.target.value)} placeholder="Energia, mineração..." value={area} />
            </label>
          </div>
          <label>
            Descrição
            <textarea onChange={(event) => setDescription(event.target.value)} placeholder="Contexto e objetivo do projeto" rows={3} value={description} />
          </label>
          {error && <p className="form-error" role="alert">{error}</p>}
          <div className="modal-footer">
            <button className="button button-secondary" onClick={onClose} type="button">Cancelar</button>
            <button className="button button-primary" disabled={saving} type="submit">
              {saving
                ? project
                  ? "Salvando..."
                  : "Criando..."
                : project
                  ? "Salvar alterações"
                  : "Criar projeto"}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}
