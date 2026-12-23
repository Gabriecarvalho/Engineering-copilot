// Runtime validation coverage for: API client request handling.
import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, createProject, listProjects, updateProject } from "./api";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("API client", () => {
  it("requests the project list without caching", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response("[]", {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await expect(listProjects()).resolves.toEqual([]);

    expect(fetchMock).toHaveBeenCalledWith(
      "http://localhost:8000/api/v1/projects?offset=0&limit=100",
      expect.objectContaining({ cache: "no-store" }),
    );
  });

  it("surfaces API validation details and the HTTP status", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Project code already exists" }), {
          status: 409,
          headers: { "Content-Type": "application/json" },
        }),
      ),
    );

    await expect(
      createProject({ name: "Pilot", code: "NR-PILOT" }),
    ).rejects.toMatchObject({
      message: "Project code already exists",
      name: "ApiError",
      status: 409,
    });
  });

  it("updates editable project fields through the API", async () => {
    const updatedProject = {
      id: "project-1",
      name: "Updated project",
      code: "NR-PILOT",
      description: null,
      area: "Mining",
      created_at: "2026-01-01T00:00:00Z",
      updated_at: "2026-01-02T00:00:00Z",
    };
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(updatedProject), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await expect(
      updateProject("project-1", {
        name: "Updated project",
        description: null,
        area: "Mining",
      }),
    ).resolves.toEqual(updatedProject);

    expect(fetchMock).toHaveBeenCalledWith(
      "http://localhost:8000/api/v1/projects/project-1",
      expect.objectContaining({
        body: JSON.stringify({
          name: "Updated project",
          description: null,
          area: "Mining",
        }),
        method: "PATCH",
      }),
    );
  });

  it("reports network failures as connection errors", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));

    await expect(listProjects()).rejects.toEqual(
      expect.objectContaining<ApiError>({
        message:
          "Não foi possível conectar à API. Verifique se o backend está em execução.",
        name: "ApiError",
        status: 0,
      }),
    );
  });
});
