"use client";

import dynamic from "next/dynamic";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { Shell } from "@/components/Shell";
import { API, api } from "@/lib/api";

const Editor = dynamic(() => import("@monaco-editor/react"), { ssr: false });

type Build = {
  id: string;
  project_id: string;
  status: string;
  summary: string;
  objective: string;
  tasks: Array<{ agent_name: string; task_description: string; status: string }>;
  events: Array<{ id: number; agent_name: string; message: string; event_type: string }>;
  tests: Array<{ test_type: string; status: string; passed: number; failed: number; output: string; duration: number }>;
  findings: Array<{ severity: string; description: string; affected_file: string }>;
  files: Array<{ path: string }>;
  preview: { running?: boolean; url?: string };
};

export default function BuildPage() {
  const params = useParams<{ id: string }>();
  const [build, setBuild] = useState<Build | null>(null);
  const [file, setFile] = useState("");
  const [content, setContent] = useState("");
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const [preview, setPreview] = useState("");

  async function refresh() {
    const next = await api<Build>(`/api/v1/builds/${params.id}`);
    setBuild(next);
  }

  useEffect(() => {
    refresh().catch((err: Error) => setError(err.message));
    const timer = setInterval(() => { refresh().catch(() => undefined); }, 800);
    return () => clearInterval(timer);
  }, [params.id]);

  const files = useMemo(() => (build?.files || []).filter((item) => item.path.includes(query)), [build, query]);

  async function openFile(path: string) {
    if (!build) return;
    const payload = await api<{ content: string }>(`/api/v1/projects/${build.project_id}/files/${path}`);
    setFile(path);
    setContent(payload.content);
  }

  async function control(action: "pause" | "resume" | "cancel") {
    await api(`/api/v1/builds/${params.id}/${action}`, { method: "POST" });
    await refresh();
  }

  async function startPreview() {
    if (!build) return;
    const result = await api<{ url: string; healthy: boolean; error: string }>(`/api/v1/projects/${build.project_id}/preview/start`, { method: "POST" });
    setPreview(result.healthy ? result.url : result.error || "Preview failed to start");
  }

  if (!build) return <Shell><p>{error || "Loading build…"}</p></Shell>;

  return (
    <Shell>
      <div style={{ display: "flex", justifyContent: "space-between", gap: 12, flexWrap: "wrap" }}>
        <div>
          <h1>{build.objective}</h1>
          <p className="muted">{build.status}. {build.summary}</p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button className="btn" type="button" onClick={() => control("pause")}>Pause</button>
          <button className="btn" type="button" onClick={() => control("resume")}>Resume</button>
          <button className="btn" type="button" onClick={() => control("cancel")}>Cancel</button>
          <button className="btn" type="button" onClick={startPreview}>Start preview</button>
        </div>
      </div>
      {preview && <p>Preview: <a href={preview} target="_blank" rel="noreferrer">{preview}</a></p>}
      {preview.startsWith("http") && <iframe title="Generated application preview" src={preview} style={{ width: "100%", height: 280, border: "1px solid var(--line)" }} />}
      <div className="workspace">
        <section className="panel">
          <h2>Files</h2>
          <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search files" />
          <div className="grid">
            {files.map((item) => <button className="file" key={item.path} type="button" onClick={() => openFile(item.path)}>{item.path}</button>)}
          </div>
        </section>
        <section className="panel">
          <h2>{file || "Editor"}</h2>
          <Editor height="360px" theme="vs-dark" path={file || "empty.txt"} value={content || "Select a file."} options={{ readOnly: true, minimap: { enabled: false } }} />
        </section>
        <section className="panel">
          <h2>Agents</h2>
          {build.tasks.map((task) => (
            <p key={task.agent_name + task.task_description}><strong>{task.agent_name}</strong> · {task.status}<br /><span className="muted">{task.task_description}</span></p>
          ))}
        </section>
        <section className="panel bottom">
          <h2>Activity, tests, and review</h2>
          <div className="grid">
            {build.events.map((event) => <p className="event" key={event.id}>{event.agent_name}: {event.message}</p>)}
          </div>
          {build.tests.map((test) => (
            <details key={test.test_type}>
              <summary>{test.test_type}: {test.status} · {test.passed} passed · {test.failed} failed · {test.duration}s</summary>
              <pre>{test.output}</pre>
            </details>
          ))}
          {build.findings.map((finding) => <p key={finding.description}>{finding.severity}: {finding.description} {finding.affected_file}</p>)}
          {build.status === "succeeded" && <ArtifactLink projectId={build.project_id} />}
        </section>
      </div>
    </Shell>
  );
}

function ArtifactLink({ projectId }: { projectId: string }) {
  const [href, setHref] = useState("");
  useEffect(() => {
    api<Array<{ id: string }>>(`/api/v1/projects/${projectId}/artifacts`).then((rows) => {
      if (rows[0]) setHref(`${API}/api/v1/artifacts/${rows[0].id}/download`);
    });
  }, [projectId]);
  if (!href) return null;
  return <p><a className="btn primary" href={href}>Download ZIP</a></p>;
}
