"use client";

import { useState } from "react";
import { Shell } from "@/components/Shell";
import { api } from "@/lib/api";

export default function IntegrationsPage() {
  const [message, setMessage] = useState("GitHub publishing stays off until you approve it. This host will not publish or deploy.");
  async function requestPublish() {
    try {
      await api("/api/v1/approvals", { method: "POST", body: JSON.stringify({ action: "github_publish", approved: false }) });
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Approval required");
    }
  }
  return (
    <Shell>
      <h1>Integrations</h1>
      <p className="muted">{message}</p>
      <button className="btn" type="button" onClick={requestPublish}>Request GitHub publish</button>
    </Shell>
  );
}
