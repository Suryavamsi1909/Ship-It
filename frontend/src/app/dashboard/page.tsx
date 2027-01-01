"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Shell } from "@/components/Shell";
import { api } from "@/lib/api";

type Project = { id: string; name: string; status: string; description: string };
type Build = { id: string; status: string; objective: string };

export default function DashboardPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [builds, setBuilds] = useState<Build[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api<Project[]>("/api/v1/projects"), api<Build[]>("/api/v1/builds")])
      .then(([nextProjects, nextBuilds]) => {
        setProjects(nextProjects);
        setBuilds(nextBuilds);
      })
      .catch((err: Error) => setError(err.message));
  }, []);

  return (
    <Shell>
      <h1>What would you like to build today?</h1>
      <p className="muted">Projects and builds below come from the Ship-It database.</p>
      {error && <p>{error}</p>}
      <p><Link className="btn primary" href="/projects/new">Start Autonomous Build</Link></p>
      <h2>Recent projects</h2>
      <div className="cards">
        {projects.length === 0 && <p className="muted">No projects yet.</p>}
        {projects.map((project) => (
          <Link className="card" key={project.id} href={`/projects/${project.id}`}>
            <strong>{project.name}</strong>
            <p className="muted">{project.status}</p>
          </Link>
        ))}
      </div>
      <h2>Builds</h2>
      <div className="grid">
        {builds.map((build) => (
          <Link className="card" key={build.id} href={`/builds/${build.id}`}>{build.status}: {build.objective}</Link>
        ))}
      </div>
    </Shell>
  );
}
