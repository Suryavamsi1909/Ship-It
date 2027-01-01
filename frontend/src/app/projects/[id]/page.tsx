"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Shell } from "@/components/Shell";
import { api } from "@/lib/api";

export default function ProjectPage() {
  const params = useParams<{ id: string }>();
  const [project, setProject] = useState<{ name: string; description: string; builds: Array<{ id: string; status: string }> } | null>(null);
  useEffect(() => { api<NonNullable<typeof project>>(`/api/v1/projects/${params.id}`).then(setProject); }, [params.id]);
  if (!project) return <Shell><p>Loading project…</p></Shell>;
  return (
    <Shell>
      <h1>{project.name}</h1>
      <p className="muted">{project.description}</p>
      <div className="grid">
        {project.builds.map((build) => <Link className="card" key={build.id} href={`/builds/${build.id}`}>{build.status}</Link>)}
      </div>
    </Shell>
  );
}
