import Link from "next/link";

export default function HomePage() {
  return (
    <main className="hero">
      <p className="muted">SHIP-IT</p>
      <h1>From idea to working software. Automatically.</h1>
      <p className="muted">Your autonomous AI software engineering team. Describe what you want to build. Ship-It plans, codes, tests, debugs and delivers.</p>
      <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
        <Link className="btn primary" href="/projects/new">Start Building</Link>
        <Link className="btn" href="/dashboard">Explore How It Works</Link>
      </div>
      <section className="panel">
        <h2>Workspace</h2>
        <p className="muted">The build workspace shows real project files, agent events, test output, and review findings from the backend. No model key is configured in this environment, so Ship-It runs in demonstration mode and can complete the TaskFlow example.</p>
      </section>
    </main>
  );
}
