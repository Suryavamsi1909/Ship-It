"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

const LINKS = [
  ["/dashboard", "Dashboard"],
  ["/projects/new", "New Project"],
  ["/projects", "All Projects"],
  ["/history", "Active Builds"],
  ["/activity", "Agent Activity"],
  ["/artifacts", "Artifacts"],
  ["/history", "Build History"],
  ["/integrations", "Integrations"],
  ["/settings", "Settings"],
];

export function Shell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [light, setLight] = useState(false);

  useEffect(() => {
    document.documentElement.dataset.theme = light ? "light" : "dark";
  }, [light]);

  return (
    <div className="shell">
      <aside>
        <Link href="/" className="brand">SHIP-IT</Link>
        <nav>
          {LINKS.map(([href, label]) => (
            <Link key={label} href={href} className={pathname === href ? "active" : ""}>
              {label}
            </Link>
          ))}
        </nav>
        <button type="button" onClick={() => setLight((value) => !value)}>
          {light ? "Dark theme" : "Light theme"}
        </button>
      </aside>
      <div className="content">{children}</div>
    </div>
  );
}
