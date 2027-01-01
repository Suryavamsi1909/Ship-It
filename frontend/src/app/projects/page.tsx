"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Shell } from "@/components/Shell";
import { api } from "@/lib/api";

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Array<{ id: string; name: string; status: string }>>([]);
  useEffect(() => { api<typeof projects>("/api/v1/projects").then(setProjects).catch(() => setProjects([])); }, []);
  return (
    <Shell>
      <h1>Projects</h1>
      <div className="grid">
        {projects.map((project) => <Link className="card" key={project.id} href={`/projects/${project.id}`}>{project.name} · {project.status}</Link>)}
      </div>
    </Shell>
  );
}
