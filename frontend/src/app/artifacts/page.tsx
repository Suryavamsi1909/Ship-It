"use client";

import { useEffect, useState } from "react";
import { Shell } from "@/components/Shell";
import { API, api } from "@/lib/api";

export default function ArtifactsPage() {
  const [rows, setRows] = useState<Array<{ id: string; name: string; checksum: string }>>([]);
  useEffect(() => {
    api<Array<{ id: string }>>("/api/v1/projects").then(async (projects) => {
      const lists = await Promise.all(projects.map((project) => api<typeof rows>(`/api/v1/projects/${project.id}/artifacts`)));
      setRows(lists.flat());
    });
  }, []);
  return (
    <Shell>
      <h1>Artifacts</h1>
      <div className="grid">
        {rows.map((row) => <a className="card" key={row.id} href={`${API}/api/v1/artifacts/${row.id}/download`}>{row.name}<br /><span className="muted">{row.checksum}</span></a>)}
      </div>
    </Shell>
  );
}
