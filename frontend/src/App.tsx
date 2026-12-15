import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type FormEvent,
} from "react";
import {
  formatLatency,
  formatRelativeTime,
  summarizeTargets,
  type CheckResult,
  type Target,
  type TargetKind,
} from "./domain";

const TOKEN_KEY = "netwatch-api-token";

async function request<T>(
  path: string,
  token: string,
  init?: RequestInit,
): Promise<T> {
  const headers = new Headers(init?.headers);
  headers.set("Accept", "application/json");
  if (init?.body) headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`/api${path}`, { ...init, headers });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail =
      body && typeof body.detail === "string"
        ? body.detail
        : body && Array.isArray(body.detail)
          ? body.detail
              .map((item: { msg?: unknown }) =>
                typeof item.msg === "string" ? item.msg : "Invalid input",
              )
              .join("; ")
          : "Request failed";
    throw new Error(`${detail} (${response.status})`);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

function Sparkline({ results }: { results: CheckResult[] }) {
  const points = [...results].reverse();
  if (points.length < 2)
    return <span className="history-empty">History builds as checks run</span>;
  const width = 300;
  const height = 48;
  const max = Math.max(...points.map((point) => point.duration_ms), 1);
  const path = points
    .map((point, index) => {
      const x = (index / (points.length - 1)) * width;
      const y = height - (point.duration_ms / max) * (height - 6) - 3;
      return `${index === 0 ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)}`;
    })
    .join(" ");
  const isHealthy = points.at(-1)?.status === "up";
  return (
    <svg
      className={`sparkline ${isHealthy ? "is-up" : "is-down"}`}
      viewBox={`0 0 ${width} ${height}`}
      role="img"
      aria-label="Recent check latency history"
    >
      <path
        d={path}
        fill="none"
        stroke="currentColor"
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function StatusMark({ status }: { status: "up" | "down" | null }) {
  const label =
    status === "up"
      ? "Operational"
      : status === "down"
        ? "Unavailable"
        : "Waiting for first check";
  return (
    <span className={`status-mark ${status ?? "unknown"}`}>
      <span aria-hidden="true" />
      {label}
    </span>
  );
}

function TargetCard({
  target,
  token,
  onDelete,
}: {
  target: Target;
  token: string;
  onDelete: (id: number) => void;
}) {
  const [history, setHistory] = useState<CheckResult[]>([]);
  const [expanded, setExpanded] = useState(false);
  const [historyError, setHistoryError] = useState("");
  const latest = target.latest_result;

  useEffect(() => {
    let active = true;
    void request<CheckResult[]>(`/targets/${target.id}/history?limit=24`, token)
      .then((items) => {
        if (active) setHistory(items);
      })
      .catch(() => {
        if (active) setHistoryError("History is temporarily unavailable.");
      });
    return () => {
      active = false;
    };
  }, [target.id, token, latest?.checked_at]);

  return (
    <article className="target-card">
      <div className="target-main">
        <div className="target-ident">
          <div className="target-icon" aria-hidden="true">
            {target.kind === "http" ? "↗" : "⌁"}
          </div>
          <div className="target-name-wrap">
            <h3>{target.name}</h3>
            <p className="target-address">
              {target.kind === "dns"
                ? `DNS ${target.record_type ?? "A"} · `
                : ""}
              {target.address}
            </p>
          </div>
        </div>
        <StatusMark status={latest?.status ?? null} />
      </div>
      <div className="target-metrics">
        <div>
          <span className="metric-label">Response</span>
          <strong>{formatLatency(latest?.duration_ms)}</strong>
        </div>
        <div>
          <span className="metric-label">Last checked</span>
          <strong>{formatRelativeTime(latest?.checked_at)}</strong>
        </div>
        <div>
          <span className="metric-label">Interval</span>
          <strong>Every {target.interval_seconds}s</strong>
        </div>
        <button
          className="text-button"
          type="button"
          onClick={() => setExpanded((value) => !value)}
          aria-expanded={expanded}
        >
          {expanded ? "Hide history" : "View history"}
        </button>
      </div>
      {latest?.error && <p className="check-error">{latest.error}</p>}
      {expanded && (
        <div className="history-panel">
          <div className="history-heading">
            <span>Response time</span>
            <span>{history.length} recent checks</span>
          </div>
          {historyError ? (
            <p className="muted">{historyError}</p>
          ) : (
            <Sparkline results={history} />
          )}
          <div className="history-list">
            {history.slice(0, 5).map((item) => (
              <div className="history-row" key={item.checked_at}>
                <StatusMark status={item.status} />
                <span>{formatRelativeTime(item.checked_at)}</span>
                <strong>{formatLatency(item.duration_ms)}</strong>
              </div>
            ))}
          </div>
        </div>
      )}
      <div className="target-footer">
        <span>Timeout {target.timeout_seconds}s</span>
        <button
          className="remove-button"
          type="button"
          onClick={() => onDelete(target.id)}
          aria-label={`Remove ${target.name}`}
        >
          Remove target
        </button>
      </div>
    </article>
  );
}

function App() {
  const [token, setToken] = useState(
    () => localStorage.getItem(TOKEN_KEY) ?? "",
  );
  const [tokenDraft, setTokenDraft] = useState(token);
  const [targets, setTargets] = useState<Target[]>([]);
  const [kind, setKind] = useState<TargetKind>("http");
  const [name, setName] = useState("");
  const [address, setAddress] = useState("");
  const [recordType, setRecordType] = useState<"A" | "AAAA">("A");
  const [interval, setInterval] = useState(60);
  const [timeout, setTimeout] = useState(5);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [bannerMessage, setBannerMessage] = useState("");

  const summary = useMemo(() => summarizeTargets(targets), [targets]);
  const refresh = useCallback(async () => {
    try {
      const result = await request<Target[]>("/targets", token);
      setTargets(result);
      setError("");
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "Unable to load targets",
      );
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    const initialTimer = window.setTimeout(() => void refresh(), 0);
    const refreshTimer = window.setInterval(() => void refresh(), 15_000);
    return () => {
      window.clearTimeout(initialTimer);
      window.clearInterval(refreshTimer);
    };
  }, [refresh]);

  const saveToken = () => {
    const normalized = tokenDraft.trim();
    if (normalized) localStorage.setItem(TOKEN_KEY, normalized);
    else localStorage.removeItem(TOKEN_KEY);
    setToken(normalized);
    setBannerMessage(
      normalized ? "API token saved in this browser." : "API token cleared.",
    );
    window.setTimeout(() => setBannerMessage(""), 3500);
  };

  const addTarget = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSaving(true);
    setError("");
    const payload = {
      name,
      kind,
      address,
      record_type: kind === "dns" ? recordType : null,
      interval_seconds: interval,
      timeout_seconds: timeout,
    };
    try {
      await request<Target>("/targets", token, {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setName("");
      setAddress("");
      setBannerMessage("Target added. Its first check will run shortly.");
      window.setTimeout(() => setBannerMessage(""), 3500);
      await refresh();
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "Unable to add target",
      );
    } finally {
      setSaving(false);
    }
  };

  const removeTarget = async (id: number) => {
    const target = targets.find((item) => item.id === id);
    if (!target || !window.confirm(`Remove ${target.name} and its history?`))
      return;
    try {
      await request<void>(`/targets/${id}`, token, { method: "DELETE" });
      await refresh();
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "Unable to remove target",
      );
    }
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="NetWatch home">
          <span className="brand-symbol" aria-hidden="true">
            <i />
            <i />
            <i />
          </span>
          <span>
            net<span>watch</span>
          </span>
        </a>
        <div className="topbar-right">
          <span className="environment-pill">
            <span /> Self-hosted
          </span>
          <button
            className="icon-button"
            type="button"
            aria-label="Refresh status"
            onClick={() => void refresh()}
          >
            ↻
          </button>
        </div>
      </header>

      <main className="page-content">
        <section className="page-heading">
          <div>
            <p className="eyebrow">NETWORK OPERATIONS</p>
            <h1>Overview</h1>
            <p className="page-subtitle">
              A clear view of the services you rely on.
            </p>
          </div>
          <p className="updated-label">Refreshes every 15 seconds</p>
        </section>

        {bannerMessage && (
          <div className="notice" role="status">
            {bannerMessage}
          </div>
        )}
        {error && (
          <div className="error-banner" role="alert">
            <span>{error}</span>
            <button type="button" onClick={() => setError("")}>
              Dismiss
            </button>
          </div>
        )}

        <section className="summary-grid" aria-label="Monitoring summary">
          <div className="summary-card">
            <div className="summary-top">
              <span>Monitored targets</span>
              <span className="summary-icon">◉</span>
            </div>
            <strong>{targets.length}</strong>
            <small>Configured checks</small>
          </div>
          <div className="summary-card">
            <div className="summary-top">
              <span>Operational</span>
              <span className="summary-dot green" />
            </div>
            <strong>{summary.up}</strong>
            <small>Latest check succeeded</small>
          </div>
          <div className="summary-card">
            <div className="summary-top">
              <span>Unavailable</span>
              <span className="summary-dot red" />
            </div>
            <strong>{summary.down}</strong>
            <small>Latest check failed</small>
          </div>
          <div className="summary-card">
            <div className="summary-top">
              <span>Awaiting data</span>
              <span className="summary-icon muted-icon">◷</span>
            </div>
            <strong>{summary.unknown}</strong>
            <small>First check pending</small>
          </div>
        </section>

        <div className="content-grid">
          <section className="targets-section">
            <div className="section-heading">
              <div>
                <p className="eyebrow">LIVE MONITORING</p>
                <h2>
                  Targets <span>{targets.length}</span>
                </h2>
              </div>
            </div>
            {loading ? (
              <div className="empty-card">Loading monitoring data…</div>
            ) : targets.length === 0 ? (
              <div className="empty-card">
                <div className="empty-mark">⌁</div>
                <h3>No targets yet</h3>
                <p>
                  Add an HTTP(S) endpoint or DNS name to start collecting real
                  measurements.
                </p>
              </div>
            ) : (
              <div className="target-list">
                {targets.map((target) => (
                  <TargetCard
                    key={target.id}
                    target={target}
                    token={token}
                    onDelete={(id) => void removeTarget(id)}
                  />
                ))}
              </div>
            )}
          </section>

          <aside className="side-column">
            <section className="panel add-panel">
              <div className="panel-heading">
                <div className="panel-icon">＋</div>
                <div>
                  <h2>Add a target</h2>
                  <p>Configure a service to monitor.</p>
                </div>
              </div>
              <form
                className="target-form"
                onSubmit={(event) => void addTarget(event)}
              >
                <label>
                  Target name
                  <input
                    required
                    minLength={1}
                    maxLength={80}
                    value={name}
                    onChange={(event) => setName(event.target.value)}
                    placeholder="Production website"
                  />
                </label>
                <label>
                  Check type
                  <select
                    value={kind}
                    onChange={(event) => {
                      setKind(event.target.value as TargetKind);
                      setAddress("");
                    }}
                  >
                    <option value="http">HTTP / HTTPS</option>
                    <option value="dns">DNS lookup</option>
                  </select>
                </label>
                <label>
                  {kind === "http" ? "URL" : "DNS hostname"}
                  <input
                    required
                    maxLength={2048}
                    type={kind === "http" ? "url" : "text"}
                    value={address}
                    onChange={(event) => setAddress(event.target.value)}
                    placeholder={
                      kind === "http"
                        ? "https://example.com/health"
                        : "example.com"
                    }
                  />
                </label>
                {kind === "dns" && (
                  <label>
                    Record type
                    <select
                      value={recordType}
                      onChange={(event) =>
                        setRecordType(event.target.value as "A" | "AAAA")
                      }
                    >
                      <option value="A">A · IPv4</option>
                      <option value="AAAA">AAAA · IPv6</option>
                    </select>
                  </label>
                )}
                <div className="form-row">
                  <label>
                    Interval
                    <select
                      value={interval}
                      onChange={(event) =>
                        setInterval(Number(event.target.value))
                      }
                    >
                      <option value={30}>30 seconds</option>
                      <option value={60}>1 minute</option>
                      <option value={300}>5 minutes</option>
                      <option value={900}>15 minutes</option>
                    </select>
                  </label>
                  <label>
                    Timeout
                    <select
                      value={timeout}
                      onChange={(event) =>
                        setTimeout(Number(event.target.value))
                      }
                    >
                      <option value={3}>3 seconds</option>
                      <option value={5}>5 seconds</option>
                      <option value={10}>10 seconds</option>
                      <option value={15}>15 seconds</option>
                    </select>
                  </label>
                </div>
                <button
                  className="primary-button"
                  type="submit"
                  disabled={saving}
                >
                  {saving ? "Adding…" : "Add target"}
                  <span aria-hidden="true">↗</span>
                </button>
                {!token && (
                  <p className="form-hint">
                    Save your API token below to enable changes.
                  </p>
                )}
              </form>
            </section>

            <section className="panel token-panel">
              <div className="panel-heading compact">
                <div className="panel-icon lock-icon">⌑</div>
                <div>
                  <h2>Access token</h2>
                  <p>Required to add or remove targets.</p>
                </div>
              </div>
              <label className="token-input-label">
                API token
                <input
                  type="password"
                  autoComplete="off"
                  value={tokenDraft}
                  onChange={(event) => setTokenDraft(event.target.value)}
                  placeholder="Enter NETWATCH_API_TOKEN"
                />
              </label>
              <button
                className="secondary-button"
                type="button"
                onClick={saveToken}
              >
                Save token
              </button>
              <p className="form-hint">
                Stored in this browser's local storage. Use NetWatch only on a
                trusted network.
              </p>
            </section>

            <section className="safety-note">
              <span aria-hidden="true">ⓘ</span>
              <div>
                <strong>Private network monitoring</strong>
                <p>
                  Private and link-local destinations are blocked by default. An
                  operator can explicitly allow RFC1918 and ULA targets in the
                  server configuration.
                </p>
              </div>
            </section>
          </aside>
        </div>
        <footer className="page-footer">
          <span>NetWatch MVP · HTTP(S) and DNS monitoring</span>
          <a
            href="https://github.com/Stardust1345/NetWatch"
            target="_blank"
            rel="noreferrer"
          >
            Project on GitHub ↗
          </a>
        </footer>
      </main>
    </div>
  );
}

export default App;
