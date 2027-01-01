"use client";

import { useEffect, useState } from "react";
import { Shell } from "@/components/Shell";
import { api } from "@/lib/api";

export default function ActivityPage() {
  const [lines, setLines] = useState<string[]>([]);
  useEffect(() => {
    api<Array<{ id: string }>>("/api/v1/builds").then(async (builds) => {
      const details = await Promise.all(builds.slice(0, 5).map((build) => api<{ events: Array<{ agent_name: string; message: string }> }>(`/api/v1/builds/${build.id}`)));
      setLines(details.flatMap((build) => build.events.map((event) => `${event.agent_name}: ${event.message}`)));
    });
  }, []);
  return (
    <Shell>
      <h1>Agent activity</h1>
      <div className="grid">{lines.map((line) => <p className="event" key={line}>{line}</p>)}</div>
    </Shell>
  );
}
