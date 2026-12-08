(function () {
  const { useState, useEffect, createElement: h } = React;

  function ScanResult({ scan }) {
    const n = scan.findings.length;
    return h("section", null,
      h("h3", null, "Repository Secret Scan"),
      h("p", { className: "status" }, "Result: ",
        h("span", { className: n ? "bad" : "ok" }, n ? "FINDINGS" : "CLEAN")),
      h("p", null, "Files scanned: " + scan.files_scanned + " · Findings: " + n),
      n > 0 && h("table", { className: "plain" },
        h("thead", null, h("tr", null, ["File", "Line", "Rule", "Match (secret masked)"].map((t) => h("th", { key: t }, t)))),
        h("tbody", null, scan.findings.map((f, i) => h("tr", { key: i },
          h("td", { className: "mono", style: { whiteSpace: "nowrap" } }, f.file), h("td", null, String(f.line)),
          h("td", { className: "mono", style: { whiteSpace: "nowrap" } }, f.rule), h("td", { className: "mono" }, f.match))))));
  }

  window.DatabaseConnection = function DatabaseConnection({ customer, onSignOut }) {
    const [envSet, setEnvSet] = useState(false);
    const [conn, setConn] = useState(null);
    const [scan, setScan] = useState(null);
    const [error, setError] = useState("");

    useEffect(() => {
      api("/api/status").then((s) => setEnvSet(s.env_set)).catch((e) => setError(e.message));
    }, []);

    async function act(path, after) {
      try { after(await api(path, { method: "POST", body: "{}" })); setError(""); }
      catch (e) { setError(e.message); }
    }
    const connect = () => act("/api/connect", setConn);
    const setEnv = () => act("/api/env/set", (s) => setEnvSet(s.env_set));
    const clearEnv = () => act("/api/env/clear", (s) => setEnvSet(s.env_set));
    const runScan = () => act("/api/scan", setScan);
    const reset = () => act("/api/reset", (s) => { setEnvSet(s.env_set); setConn(null); setScan(null); });

    return h("div", null,
      h("h1", null, "Payment Portal"),
      h("h2", null, "Database Connection"),
      h("p", null, "Signed-in customer: ", h("strong", null, customer), " ",
        h("button", { onClick: onSignOut }, "Sign out")),

      h("section", null,
        h("h3", null, "Connection Status"),
        h("p", null, "Environment variable DATABASE_URL: ",
          h("strong", { className: envSet ? "ok" : "gray" }, envSet ? "SET" : "NOT SET"),
          h("span", { className: "gray" }, " (value is never shown)")),
        h("p", null, "Last connection attempt: ",
          !conn ? h("span", { className: "gray" }, "none yet")
                : h("span", null, h("strong", { className: conn.connected ? "ok" : "bad" },
                    conn.connected ? "CONNECTED" : "FAILED"), " — " + conn.message))),

      h("section", null,
        h("h3", null, "Actions"),
        h("button", { onClick: connect }, "Connect to Database"),
        h("button", { onClick: runScan }, "Run Repository Secret Scan"),
        h("button", { onClick: setEnv }, "Set DATABASE_URL (simulate deployment)"),
        h("button", { onClick: clearEnv }, "Clear DATABASE_URL"),
        h("button", { onClick: reset }, "Reset Demo"),
        h("p", { className: "gray", style: { fontSize: "12px" } },
          "Set / Clear stand in for a deployment platform or secret manager supplying the variable to the running service.")),

      error && h("p", { className: "bad" }, error),
      scan && h(ScanResult, { scan }),

      h("p", { className: "notice" },
        "Training notice: the database is a mock and the credential is a fictional placeholder. No real data is used."));
  };
})();
