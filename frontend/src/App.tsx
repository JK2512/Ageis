import { useEffect, useMemo, useState } from "react";
import {
  Activity, ArrowDownRight, ArrowUpRight, BarChart3, Bell,
  BriefcaseBusiness, CheckCircle2, Command, LayoutDashboard,
  Menu, Moon, Play, RefreshCw, Settings, ShieldCheck, Sun,
  Users, Wallet, X, Zap,
} from "lucide-react";
import {
  Bar, BarChart, CartesianGrid, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from "recharts";
import "./App.css";
type Theme = "light" | "dark" | "system";

type PerformanceMetrics = {
  observations: number;
  total_return: number;
  cagr: number;
  annualized_volatility: number;
  maximum_drawdown: number;
  sharpe_ratio: number;
};

type SimulationResult = {
  status: string;
  summary: {
    clients: number;
    trading_days: number;
    years: number;
    scenario: string;
    executed_trades: number;
    rejected_trades: number;
    compliance_breaches: number;
    initial_assets: string;
    final_assets: string;
    invariant_checks: number;
    invariant_failures: number;
    rejection_reasons: Record<string, number>;
  };
  aggregate_metrics: PerformanceMetrics | null;
  client_metrics: Record<string, PerformanceMetrics>;
};

const API_URL = "http://127.0.0.1:8000";

const navigation = [
  { label: "Overview", icon: LayoutDashboard },
  { label: "Clients", icon: Users },
  { label: "Portfolios", icon: BriefcaseBusiness },
  { label: "Trading activity", icon: Activity },
  { label: "Compliance", icon: ShieldCheck },
  { label: "Simulation lab", icon: BarChart3 },
];

const formatMoney = (value: number) =>
  new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(value);

const formatPercent = (value?: number) =>
  value === undefined ? "—" : `${(value * 100).toFixed(2)}%`;

function App() {
  const [theme, setTheme] = useState<Theme>(() => {
    return (localStorage.getItem("aegis-theme") as Theme) || "dark";
  });
  const [activePage, setActivePage] = useState("Overview");
  const [mobileMenu, setMobileMenu] = useState(false);
  const [clients, setClients] = useState("50");
  const [tradingDays, setTradingDays] = useState("504");
  const [scenario, setScenario] = useState("BASELINE");
  const [result, setResult] = useState<SimulationResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [apiStatus, setApiStatus] = useState<"checking" | "online" | "offline">("checking");

  const isDark = theme === "dark" ||
    (theme === "system" && window.matchMedia("(prefers-color-scheme: dark)").matches);

  useEffect(() => {
    localStorage.setItem("aegis-theme", theme);
    document.documentElement.classList.toggle("dark", isDark);
  }, [theme, isDark]);

  useEffect(() => {
    let mounted = true;
    fetch(`${API_URL}/api/health`)
      .then((response) => {
        if (!response.ok) throw new Error("API unavailable");
        return response.json();
      })
      .then(() => mounted && setApiStatus("online"))
      .catch(() => mounted && setApiStatus("offline"));
    return () => { mounted = false; };
  }, []);

  const chartData = useMemo(() => {
    if (!result) return [];
    return Object.entries(result.client_metrics).map(([client, metrics]) => ({
      client: client.replace("client_", "").replace("Client_", ""),
      return: Number((metrics.total_return * 100).toFixed(2)),
    })).sort((a, b) => b.return - a.return);
  }, [result]);

  async function runSimulation() {
    setLoading(true);
    setError("");
    setResult(null);
    const clientCount = Number(clients);
const dayCount = Number(tradingDays);

if (!Number.isInteger(clientCount) || clientCount < 1 || clientCount > 500) {
  setError("Enter a whole number of clients between 1 and 500.");
  setLoading(false);
  return;
}

if (!Number.isInteger(dayCount) || dayCount < 1 || dayCount > 5000) {
  setError("Enter a whole number of trading days between 1 and 5000.");
  setLoading(false);
  return;
}
    try {
      const response = await fetch(`${API_URL}/api/simulations/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          clients: clientCount,
          trading_days: dayCount,
          initial_cash: 100000,
          scenario,
        }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "Simulation request failed.");
      }
      setResult(data as SimulationResult);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to connect to Aegis API.");
    } finally {
      setLoading(false);
    }
  }

  const summary = result?.summary;
  const metrics = result?.aggregate_metrics;
  const finalAssets = summary ? Number(summary.final_assets) : 0;
  const initialAssets = summary ? Number(summary.initial_assets) : 0;
  const netChange = finalAssets - initialAssets;

  return (
    <div className={`app-shell ${isDark ? "dark" : "light"}`}>
      {mobileMenu && <button className="mobile-overlay" onClick={() => setMobileMenu(false)} aria-label="Close menu" />}

      <aside className={`sidebar ${mobileMenu ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark"><Command size={22} /></div>
          <div>
            <div className="brand-name">AEGIS</div>
            <div className="brand-caption">PORTFOLIO INTELLIGENCE</div>
          </div>
          <button className="icon-button mobile-close" onClick={() => setMobileMenu(false)} aria-label="Close navigation"><X size={19} /></button>
        </div>

        <div className="workspace-label">WORKSPACE</div>
        <nav className="nav-list">
          {navigation.map(({ label, icon: Icon }) => (
            <button
              key={label}
              className={`nav-item ${activePage === label ? "nav-active" : ""}`}
              onClick={() => { setActivePage(label); setMobileMenu(false); }}
            >
              <Icon size={18} strokeWidth={1.8} />
              <span>{label}</span>
              {label === "Compliance" && <span className="nav-dot" />}
            </button>
          ))}
        </nav>

        <div className="sidebar-spacer" />
        <div className="sidebar-status">
          <div className="status-heading"><span className={`status-dot ${apiStatus}`} /> SYSTEM STATUS</div>
          <div className="status-main">{apiStatus === "online" ? "All systems operational" : apiStatus === "offline" ? "API disconnected" : "Checking connection..."}</div>
          <div className="status-sub">Aegis Intelligence Engine</div>
        </div>
        <button className={`nav-item ${activePage === "Settings" ? "nav-active" : ""}`} onClick={() => setActivePage("Settings")}>
          <Settings size={18} /><span>Settings</span>
        </button>
        <div className="sidebar-footer">AEGIS PLATFORM <span>v1.0</span></div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button className="icon-button mobile-menu-button" onClick={() => setMobileMenu(true)} aria-label="Open menu"><Menu size={20} /></button>
            <div className="breadcrumb">Workspace <span>/</span> <strong>{activePage}</strong></div>
          </div>
          <div className="topbar-actions">
            <div className="connection-pill"><span className={`status-dot ${apiStatus}`} />{apiStatus === "online" ? "Engine connected" : apiStatus === "offline" ? "Engine offline" : "Connecting"}</div>
            <div className="theme-switch" aria-label="Theme selector">
              <button className={theme === "light" ? "theme-selected" : ""} onClick={() => setTheme("light")} aria-label="Light theme"><Sun size={16} /></button>
              <button className={theme === "dark" ? "theme-selected" : ""} onClick={() => setTheme("dark")} aria-label="Dark theme"><Moon size={16} /></button>
              <button className={theme === "system" ? "theme-selected" : ""} onClick={() => setTheme("system")} aria-label="System theme"><Settings size={15} /></button>
            </div>
            <button className="icon-button notification-button" aria-label="Notifications"><Bell size={18} /><span /></button>
            <div className="avatar">A</div>
          </div>
        </header>

        <div className="page-content">
          <section className="page-heading">
            <div>
              <div className="eyebrow"><span className="eyebrow-line" /> INTELLIGENT WEALTH MANAGEMENT</div>
              <h1>{activePage === "Overview" ? "Command Center" : activePage}</h1>
              <p className="page-subtitle">Your portfolio operations, performance and risk — in one place.</p>
            </div>
            <div className="heading-actions">
              <button className="secondary-button" onClick={() => { setResult(null); setError(""); }}><RefreshCw size={16} /> Reset view</button>
              <button className="primary-button" onClick={runSimulation} disabled={loading || apiStatus !== "online"}>
                {loading ? <RefreshCw className="spin" size={16} /> : <Play size={16} fill="currentColor" />}
                {loading ? "Running simulation" : "Run simulation"}
              </button>
            </div>
          </section>

          {error && <div className="error-banner"><X size={17} />{error}</div>}

          <section className="simulation-panel">
            <div className="simulation-intro">
              <div className="simulation-icon"><Zap size={19} /></div>
              <div><h3>Simulation controls</h3><p>Configure and execute a portfolio simulation</p></div>
            </div>
            <div className="simulation-fields">
             <label>CLIENT ACCOUNTS
  <input
    type="number"
    min="1"
    max="500"
    value={clients}
    onChange={(e) => setClients(e.target.value)}
    placeholder="Enter clients"
  />
</label>

              <label>TRADING DAYS
  <input
    type="number"
    min="1"
    max="5000"
    value={tradingDays}
    onChange={(e) => setTradingDays(e.target.value)}
    placeholder="Enter trading days"
  />
</label>
              <label>MARKET SCENARIO
                <select value={scenario} onChange={(e) => setScenario(e.target.value)}>
  <option value="BASELINE">Baseline</option>
  <option value="CRASH">Crash stress</option>
  <option value="VOLATILITY">High volatility</option>
  <option value="RECOVERY">Recovery</option>
</select>
              </label>
            </div>
          </section>

          <div className="section-title-row">
            <div><h2>Portfolio overview</h2><p>Live results from the Aegis simulation engine</p></div>
            {summary && <span className="run-label"><CheckCircle2 size={14} /> SIMULATION COMPLETED</span>}
          </div>

          <section className="metrics-grid">
            <MetricCard icon={<Wallet size={18} />} label="TOTAL ASSETS" value={summary ? formatMoney(finalAssets) : "—"} detail={summary ? `${summary.clients} client accounts` : "Run a simulation to populate"} />
            <MetricCard icon={<Activity size={18} />} label="NET CHANGE" value={summary ? `${netChange >= 0 ? "+" : ""}${formatMoney(netChange)}` : "—"} detail={summary ? `${formatPercent(metrics?.total_return)} total return` : "Awaiting simulation"} positive={netChange >= 0} />
            <MetricCard icon={<BarChart3 size={18} />} label="ANNUALIZED RETURN" value={formatPercent(metrics?.cagr)} detail={metrics ? `${formatPercent(metrics.annualized_volatility)} annualized volatility` : "Awaiting simulation"} />
            <MetricCard icon={<ShieldCheck size={18} />} label="COMPLIANCE BREACHES" value={summary ? String(summary.compliance_breaches) : "—"} detail={summary ? `${summary.invariant_failures} invariant failures` : "Awaiting simulation"} positive={summary ? summary.compliance_breaches === 0 : undefined} />
          </section>

          <section className="content-grid">
            <div className="panel performance-panel">
              <div className="panel-heading">
                <div><h3>Client performance</h3><p>Return by client account</p></div>
                <span className="panel-tag">INDIVIDUAL RETURNS</span>
              </div>
              {chartData.length > 0 ? (
                <div className="chart-wrap">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData} margin={{ top: 12, right: 8, left: 0, bottom: 4 }}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="var(--chart-grid)" />
                      <XAxis dataKey="client" tick={{ fill: "var(--muted)", fontSize: 10 }} axisLine={false} tickLine={false} />
                      <YAxis tickFormatter={(v) => `${v}%`} tick={{ fill: "var(--muted)", fontSize: 11 }} axisLine={false} tickLine={false} />
                      <Tooltip formatter={(value) => [`${value}%`, "Return"]} contentStyle={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 10, color: "var(--text)" }} />
                      <Bar dataKey="return" fill="#10B981" radius={[4, 4, 0, 0]} maxBarSize={22} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="chart-empty"><div className="empty-chart-icon"><BarChart3 size={25} /></div><strong>No performance data yet</strong><span>Run your first simulation to see client-level returns here.</span></div>
              )}
              {chartData.length > 0 && <div className="chart-footer"><span>{chartData.length} client accounts</span><span>Source: Aegis engine</span></div>}
            </div>

            <div className="right-column">
              <div className="panel risk-panel">
                <div className="panel-heading"><div><h3>Risk intelligence</h3><p>Portfolio risk indicators</p></div><ShieldCheck size={18} className="panel-icon" /></div>
                <RiskRow label="Maximum drawdown" value={formatPercent(metrics?.maximum_drawdown)} />
                <RiskRow label="Annualized volatility" value={formatPercent(metrics?.annualized_volatility)} />
                <RiskRow label="Sharpe ratio" value={metrics ? metrics.sharpe_ratio.toFixed(2) : "—"} />
                <RiskRow label="Invariant checks" value={summary ? summary.invariant_checks.toLocaleString() : "—"} />
              </div>
              <div className="panel activity-panel">
                <div className="panel-heading"><div><h3>Execution summary</h3><p>Trading engine activity</p></div><Activity size={18} className="panel-icon" /></div>
                <div className="activity-stat"><span>Executed trades</span><strong>{summary ? summary.executed_trades.toLocaleString() : "—"}</strong></div>
                <div className="activity-stat"><span>Rejected trades</span><strong>{summary ? summary.rejected_trades.toLocaleString() : "—"}</strong></div>
                <div className="activity-stat"><span>Initial assets</span><strong>{summary ? formatMoney(initialAssets) : "—"}</strong></div>
                <div className="activity-stat"><span>Final assets</span><strong>{summary ? formatMoney(finalAssets) : "—"}</strong></div>
              </div>
            </div>
          </section>

          <section className="bottom-grid">
            <div className="panel integrity-panel">
              <div className="panel-heading"><div><h3>System integrity</h3><p>Automated invariant monitoring</p></div><CheckCircle2 size={18} className="panel-icon green-icon" /></div>
              <div className="integrity-content">
                <div className="integrity-score">{summary ? (summary.invariant_failures === 0 ? "100%" : "—") : "—"}<span>INTEGRITY STATUS</span></div>
                <div className="integrity-details">
                  <div><span>Invariant checks</span><strong>{summary ? summary.invariant_checks.toLocaleString() : "—"}</strong></div>
                  <div><span>Failures detected</span><strong>{summary ? summary.invariant_failures : "—"}</strong></div>
                  <div><span>Compliance breaches</span><strong>{summary ? summary.compliance_breaches : "—"}</strong></div>
                </div>
              </div>
            </div>
            <div className="panel engine-panel">
              <div className="panel-heading"><div><h3>Engine status</h3><p>Backend connectivity</p></div><Activity size={18} className="panel-icon" /></div>
              <div className="engine-status-row"><span className={`status-dot ${apiStatus}`} /> <strong>{apiStatus === "online" ? "Connected" : apiStatus === "offline" ? "Disconnected" : "Checking..."}</strong></div>
              <p className="engine-url">{API_URL}</p>
              <div className="engine-footnote">FastAPI · Aegis Portfolio Intelligence API</div>
            </div>
          </section>

          <footer className="page-footer"><span>AEGIS PORTFOLIO INTELLIGENCE</span><span>Built for disciplined, risk-aware portfolio management</span></footer>
        </div>
      </main>
    </div>
  );
}

function MetricCard({ icon, label, value, detail, positive }: {
  icon: React.ReactNode; label: string; value: string; detail: string; positive?: boolean;
}) {
  return (
    <div className="panel metric-card">
      <div className="metric-top"><span className="metric-icon">{icon}</span><span className="metric-label">{label}</span></div>
      <div className="metric-value">{value}</div>
      <div className={`metric-detail ${positive === true ? "detail-positive" : positive === false ? "detail-negative" : ""}`}>
        {positive === true ? <ArrowUpRight size={14} /> : positive === false ? <ArrowDownRight size={14} /> : null}
        {detail}
      </div>
    </div>
  );
}

function RiskRow({ label, value }: { label: string; value: string }) {
  return <div className="risk-row"><span>{label}</span><strong>{value}</strong></div>;
}

export default App;
