import { useEffect, useState } from "react";

const apiUrl = import.meta.env.VITE_API_URL || "http://localhost:8000";

type Status = {
  status: string;
  started_at: number | null;
  ended_at: number | null;
  pnl: number;
  trades: number;
  reason: string | null;
};

type LogResponse = {
  lines: string[];
};

const initialChecklist = {
  capital_autorizado: 1000,
  max_perda_sessao_pct: 5,
  max_perda_trade_pct: 1,
  ativos_permitidos: "BTCUSDT",
  limite_trades: 5,
  duracao_minutos: 30,
  max_slippage_pct: 0.5,
  max_volatilidade_pct: 2,
  confirmacao: "",
};

export default function App() {
  const [checklist, setChecklist] = useState(initialChecklist);
  const [symbol, setSymbol] = useState("BTCUSDT");
  const [mode, setMode] = useState("PAPER");
  const [status, setStatus] = useState<Status | null>(null);
  const [logs, setLogs] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);

  const fetchStatus = async () => {
    const response = await fetch(`${apiUrl}/session/status`);
    const data = await response.json();
    setStatus(data);
  };

  const fetchLogs = async () => {
    const response = await fetch(`${apiUrl}/logs/tail?lines=80`);
    const data: LogResponse = await response.json();
    setLogs(data.lines);
  };

  useEffect(() => {
    fetchStatus();
    fetchLogs();
    const interval = setInterval(() => {
      fetchStatus();
      fetchLogs();
    }, 3000);
    return () => clearInterval(interval);
  }, []);

  const handleStart = async () => {
    setLoading(true);
    try {
      const payload = {
        mode,
        symbol,
        checklist: {
          ...checklist,
          ativos_permitidos: checklist.ativos_permitidos
            .split(",")
            .map((item) => item.trim())
            .filter(Boolean),
        },
      };
      const response = await fetch(`${apiUrl}/session/start`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!response.ok) {
        const error = await response.json();
        alert(error.detail || "Falha ao iniciar sessão");
        return;
      }
      const data = await response.json();
      setStatus(data);
    } finally {
      setLoading(false);
    }
  };

  const handleStop = async () => {
    setLoading(true);
    try {
      const response = await fetch(`${apiUrl}/session/stop`, { method: "POST" });
      const data = await response.json();
      setStatus(data);
    } finally {
      setLoading(false);
    }
  };

  const updateChecklist = (field: string, value: string | number) => {
    setChecklist((prev) => ({ ...prev, [field]: value }));
  };

  return (
    <div style={{ fontFamily: "Arial, sans-serif", padding: "2rem", maxWidth: 900, margin: "0 auto" }}>
      <h1>Trader Bot - Painel de Controle</h1>
      <section style={{ border: "1px solid #ddd", padding: "1rem", marginBottom: "1.5rem" }}>
        <h2>Checklist de Segurança</h2>
        <div style={{ display: "grid", gap: "0.75rem", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))" }}>
          <label>
            Capital autorizado
            <input
              type="number"
              value={checklist.capital_autorizado}
              onChange={(e) => updateChecklist("capital_autorizado", Number(e.target.value))}
            />
          </label>
          <label>
            Máx. perda sessão (%)
            <input
              type="number"
              value={checklist.max_perda_sessao_pct}
              onChange={(e) => updateChecklist("max_perda_sessao_pct", Number(e.target.value))}
            />
          </label>
          <label>
            Máx. perda trade (%)
            <input
              type="number"
              value={checklist.max_perda_trade_pct}
              onChange={(e) => updateChecklist("max_perda_trade_pct", Number(e.target.value))}
            />
          </label>
          <label>
            Ativos permitidos (separados por vírgula)
            <input
              type="text"
              value={checklist.ativos_permitidos}
              onChange={(e) => updateChecklist("ativos_permitidos", e.target.value)}
            />
          </label>
          <label>
            Limite de trades
            <input
              type="number"
              value={checklist.limite_trades}
              onChange={(e) => updateChecklist("limite_trades", Number(e.target.value))}
            />
          </label>
          <label>
            Duração (minutos)
            <input
              type="number"
              value={checklist.duracao_minutos}
              onChange={(e) => updateChecklist("duracao_minutos", Number(e.target.value))}
            />
          </label>
          <label>
            Máx. slippage (%)
            <input
              type="number"
              value={checklist.max_slippage_pct}
              onChange={(e) => updateChecklist("max_slippage_pct", Number(e.target.value))}
            />
          </label>
          <label>
            Máx. volatilidade (%)
            <input
              type="number"
              value={checklist.max_volatilidade_pct}
              onChange={(e) => updateChecklist("max_volatilidade_pct", Number(e.target.value))}
            />
          </label>
          <label>
            Confirmação (digite CONFIRMO)
            <input
              type="text"
              value={checklist.confirmacao}
              onChange={(e) => updateChecklist("confirmacao", e.target.value)}
            />
          </label>
        </div>
      </section>

      <section style={{ border: "1px solid #ddd", padding: "1rem", marginBottom: "1.5rem" }}>
        <h2>Configuração da Sessão</h2>
        <div style={{ display: "flex", gap: "1rem", flexWrap: "wrap" }}>
          <label>
            Símbolo
            <input type="text" value={symbol} onChange={(e) => setSymbol(e.target.value)} />
          </label>
          <label>
            Modo
            <select value={mode} onChange={(e) => setMode(e.target.value)}>
              <option value="PAPER">PAPER</option>
              <option value="LIVE">LIVE</option>
            </select>
          </label>
        </div>
        <div style={{ marginTop: "1rem", display: "flex", gap: "1rem" }}>
          <button onClick={handleStart} disabled={loading}>
            Iniciar Sessão
          </button>
          <button onClick={handleStop} disabled={loading}>
            Parar (Kill Switch)
          </button>
        </div>
      </section>

      <section style={{ border: "1px solid #ddd", padding: "1rem", marginBottom: "1.5rem" }}>
        <h2>Status</h2>
        {status ? (
          <ul>
            <li>Estado: {status.status}</li>
            <li>Trades: {status.trades}</li>
            <li>PNL: {status.pnl.toFixed(2)}</li>
            <li>Motivo: {status.reason || "-"}</li>
          </ul>
        ) : (
          <p>Carregando...</p>
        )}
      </section>

      <section style={{ border: "1px solid #ddd", padding: "1rem" }}>
        <h2>Logs (tail)</h2>
        <div
          style={{
            background: "#111",
            color: "#0f0",
            padding: "1rem",
            height: "240px",
            overflowY: "auto",
            fontFamily: "monospace",
          }}
        >
          {logs.length === 0 ? <p>Sem logs ainda.</p> : logs.map((line, index) => <div key={index}>{line}</div>)}
        </div>
      </section>
    </div>
  );
}
