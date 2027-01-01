"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Shell } from "@/components/Shell";
import { api } from "@/lib/api";

export default function HistoryPage() {
  const [builds, setBuilds] = useState<Array<{ id: string; status: string; objective: string }>>([]);
  useEffect(() => { api<typeof builds>("/api/v1/builds").then(setBuilds); }, []);
  return (
    <Shell>
      <h1>Build history</h1>
      <div className="grid">{builds.map((build) => <Link className="card" key={build.id} href={`/builds/${build.id}`}>{build.status}: {build.objective}</Link>)}</div>
    </Shell>
  );
}
