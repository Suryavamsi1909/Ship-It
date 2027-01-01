"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { Shell } from "@/components/Shell";
import { api } from "@/lib/api";

export default function NewProjectPage() {
  const router = useRouter();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      const project = await api<{ id: string }>("/api/v1/projects", {
        method: "POST",
        body: JSON.stringify({
          name: form.get("name"),
          description: form.get("description"),
          project_type: form.get("project_type"),
          technology_stack: {
            frontend: form.get("frontend"),
            backend: form.get("backend"),
            database: form.get("database"),
          },
        }),
      });
      const build = await api<{ id: string }>(`/api/v1/projects/${project.id}/build`, { method: "POST", body: JSON.stringify({}) });
      router.push(`/builds/${build.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start the build");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Shell>
      <h1>New project</h1>
      <form className="panel grid" onSubmit={onSubmit}>
        <label>Project name<input name="name" required defaultValue="TaskFlow" /></label>
        <label>Requirement<textarea name="description" required rows={6} defaultValue="Build TaskFlow, a project management platform with authentication, projects, tasks, assignments, priorities, due dates, comments, and analytics." /></label>
        <label>Project type<select name="project_type" defaultValue="fullstack"><option value="fullstack">Full-stack web application</option><option value="api">REST API</option><option value="cli">CLI application</option></select></label>
        <label>Frontend<select name="frontend" defaultValue="html"><option value="html">HTML and CSS</option><option value="react">React</option><option value="next">Next.js</option></select></label>
        <label>Backend<select name="backend" defaultValue="fastapi"><option value="fastapi">FastAPI</option><option value="flask">Flask</option><option value="node">Node.js</option></select></label>
        <label>Database<select name="database" defaultValue="sqlite"><option value="sqlite">SQLite</option><option value="postgres">PostgreSQL</option></select></label>
        <button className="btn primary" disabled={busy} type="submit">{busy ? "Starting…" : "Start Autonomous Build"}</button>
        {error && <p>{error}</p>}
      </form>
    </Shell>
  );
}
