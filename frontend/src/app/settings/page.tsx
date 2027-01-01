"use client";

import { FormEvent, useEffect, useState } from "react";
import { Shell } from "@/components/Shell";
import { api } from "@/lib/api";

type Provider = { provider: string; model: string; configured: boolean; api_key_masked: string; demonstration_mode: boolean };

export default function SettingsPage() {
  const [provider, setProvider] = useState<Provider | null>(null);
  const [message, setMessage] = useState("");

  useEffect(() => { api<Provider>("/api/v1/providers").then(setProvider); }, []);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const saved = await api<Provider>("/api/v1/providers/configure", {
      method: "POST",
      body: JSON.stringify({ provider: form.get("provider"), model: form.get("model"), api_key: form.get("api_key") }),
    });
    setProvider(saved);
    setMessage("Provider settings saved on the server. The key is not shown again.");
  }

  async function test() {
    const result = await api<{ ok: boolean; message: string }>("/api/v1/providers/test", { method: "POST" });
    setMessage(result.message);
  }

  return (
    <Shell>
      <h1>Provider settings</h1>
      <p className="muted">{provider?.demonstration_mode ? "Demonstration mode is active. No model is connected." : "A provider key is stored on the server."}</p>
      <form className="panel grid" onSubmit={save}>
        <label>Provider<select name="provider" defaultValue={provider?.provider || "demonstration"}><option value="demonstration">Demonstration</option><option value="openai">OpenAI</option><option value="xai">xAI</option><option value="anthropic">Anthropic</option></select></label>
        <label>Model<input name="model" defaultValue={provider?.model || ""} placeholder="Model name" /></label>
        <label>API key<input name="api_key" type="password" placeholder={provider?.api_key_masked || "Stored on the server only"} /></label>
        <button className="btn primary" type="submit">Save</button>
        <button className="btn" type="button" onClick={test}>Test connection</button>
      </form>
      {message && <p>{message}</p>}
    </Shell>
  );
}
