import React, { useEffect, useState } from "react";
import Dashboard from "./pages/Dashboard";
import Calls from "./pages/Calls";
import Policies from "./pages/Policies";

const tabs = [
  ["dashboard", "Overview"],
  ["calls", "Calls & Upload"],
  ["policies", "Policies"],
];

export default function App() {
  const [tab, setTab] = useState("dashboard");

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-900">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div><h1 className="text-xl font-bold text-cyan-400">TrustGuard AI</h1><p className="text-xs text-slate-400">Voice Agent Safety Monitor</p></div>
          <nav className="flex gap-2">
            {tabs.map(([key, label]) => (
              <button key={key} onClick={() => setTab(key)} className={`rounded-lg px-4 py-2 text-sm ${tab === key ? "bg-cyan-500 text-slate-950" : "text-slate-300 hover:bg-slate-800"}`}>{label}</button>
            ))}
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-6 py-8">
        {tab === "dashboard" && <Dashboard />}
        {tab === "calls" && <Calls />}
        {tab === "policies" && <Policies />}
      </main>
    </div>
  );
}
