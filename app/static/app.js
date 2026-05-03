const state = {
    token: localStorage.getItem("trading_dashboard_token") || "",
};

function setStatus(message, isError = false) {
    const box = document.getElementById("status-box");
    if (!box) {
        return;
    }
    box.textContent = message;
    box.style.color = isError ? "#ff7b72" : "#ffc857";
}

function byId(id) {
    return document.getElementById(id);
}

function formatPrice(value) {
    const numeric = Number(value);
    if (!Number.isFinite(numeric)) {
        return value ?? "-";
    }
    return numeric.toLocaleString(undefined, { maximumFractionDigits: 6 });
}

function formatDate(value) {
    if (!value) {
        return "-";
    }
    return new Date(value).toLocaleString();
}

async function apiFetch(url, options = {}) {
    const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
    if (state.token) {
        headers.Authorization = `Bearer ${state.token}`;
    }

    const response = await fetch(url, { ...options, headers });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
        throw new Error(data.error || data.details || "Request failed");
    }
    return data;
}

function bindRequestCodeForm() {
    const formEl = byId("request-code-form");
    if (!formEl) {
        return;
    }
    formEl.addEventListener("submit", async (event) => {
        event.preventDefault();
        const form = new FormData(event.target);
        try {
            const data = await apiFetch("/signup/request-code", {
                method: "POST",
                body: JSON.stringify({
                    username: form.get("username"),
                    email: form.get("email"),
                }),
            });
            sessionStorage.setItem("pending_signup_username", form.get("username"));
            sessionStorage.setItem("pending_signup_email", form.get("email"));
            setStatus(
                data.dev_verification_code
                    ? `Code sent to email. Development code: ${data.dev_verification_code}`
                    : "Verification code sent to email. You can open it on your phone."
            );
            window.setTimeout(() => {
                window.location.href = "/signup-page";
            }, 900);
        } catch (error) {
            setStatus(error.message, true);
        }
    });
}

function bindSignupForm() {
    const formEl = byId("signup-form");
    if (!formEl) {
        return;
    }
    const storedUsername = sessionStorage.getItem("pending_signup_username");
    const storedEmail = sessionStorage.getItem("pending_signup_email");
    if (storedUsername && formEl.elements.username) {
        formEl.elements.username.value = storedUsername;
    }
    if (storedEmail && formEl.elements.email) {
        formEl.elements.email.value = storedEmail;
    }
    formEl.addEventListener("submit", async (event) => {
        event.preventDefault();
        const form = new FormData(event.target);
        try {
            const data = await apiFetch("/signup", {
                method: "POST",
                body: JSON.stringify({
                    username: form.get("username"),
                    email: form.get("email"),
                    code: form.get("code"),
                    password: form.get("password"),
                }),
            });
            state.token = data.token;
            localStorage.setItem("trading_dashboard_token", data.token);
            setStatus(`Signup complete. Logged in as ${data.user.username}.`);
            window.setTimeout(() => {
                window.location.href = data.redirect_url || "/dashboard";
            }, 700);
        } catch (error) {
            setStatus(error.message, true);
        }
    });
}

function bindLoginForm() {
    const formEl = byId("login-form");
    if (!formEl) {
        return;
    }
    formEl.addEventListener("submit", async (event) => {
        event.preventDefault();
        const form = new FormData(event.target);
        try {
            const data = await apiFetch("/login", {
                method: "POST",
                body: JSON.stringify({
                    username: form.get("username"),
                    password: form.get("password"),
                }),
            });
            state.token = data.token;
            localStorage.setItem("trading_dashboard_token", data.token);
            setStatus(`Login complete. Welcome back, ${data.user.username}.`);
            window.setTimeout(() => {
                window.location.href = data.redirect_url || "/dashboard";
            }, 700);
        } catch (error) {
            setStatus(error.message, true);
        }
    });
}

function renderAnalysis(history) {
    const target = byId("analysis-output");
    if (!target) {
        return;
    }
    if (!history.length) {
        target.textContent = "No history available.";
        return;
    }
    const first = Number(history[0].close_price ?? history[0].price);
    const last = Number(history[history.length - 1].close_price ?? history[history.length - 1].price);
    const high = Math.max(...history.map((item) => Number(item.close_price ?? item.price)));
    const low = Math.min(...history.map((item) => Number(item.close_price ?? item.price)));
    const change = last - first;
    const percent = first ? (change / first) * 100 : 0;
    const direction = change > 0 ? "upward" : change < 0 ? "downward" : "sideways";

    target.innerHTML = `
        <p>The market is moving <strong>${direction}</strong> in the selected period.</p>
        <p>Price changed by <strong>${formatPrice(change)}</strong> (${percent.toFixed(2)}%).</p>
        <p>The selected range moved between <strong>${formatPrice(low)}</strong> and <strong>${formatPrice(high)}</strong>.</p>
    `;
}

function renderHistoryTable(history) {
    const target = byId("history-output");
    if (!target) {
        return;
    }
    if (!history.length) {
        target.textContent = "No history available.";
        return;
    }

    const rows = history.slice(-12).reverse().map((item) => `
        <tr>
            <td>${formatDate(item.captured_at)}</td>
            <td>${formatPrice(item.open_price ?? item.price)}</td>
            <td>${formatPrice(item.high_price ?? item.price)}</td>
            <td>${formatPrice(item.low_price ?? item.price)}</td>
            <td>${formatPrice(item.close_price ?? item.price)}</td>
        </tr>
    `).join("");

    target.innerHTML = `
        <table class="history-table">
            <thead>
                <tr>
                    <th>Time</th>
                    <th>Open</th>
                    <th>High</th>
                    <th>Low</th>
                    <th>Close</th>
                </tr>
            </thead>
            <tbody>${rows}</tbody>
        </table>
    `;
}

function renderWatchlist(items) {
    const target = byId("watchlist-output");
    if (!target) {
        return;
    }
    if (!items.length) {
        target.textContent = "No assets in watchlist yet.";
        return;
    }
    target.innerHTML = items.map((item) => `
        <div class="watchlist-item">
            <strong>${item.symbol}</strong>
            <span>Latest price: ${item.latest_price ? formatPrice(item.latest_price) : "not loaded yet"}</span>
        </div>
    `).join("");
}

function renderChart(history) {
    const line = byId("chart-line");
    const area = byId("chart-area");
    const points = byId("chart-points");
    if (!line || !area || !points) {
        return;
    }
    if (!history.length) {
        line.setAttribute("d", "");
        area.setAttribute("d", "");
        points.innerHTML = "";
        return;
    }

    const values = history.map((item) => Number(item.close_price ?? item.price));
    const min = Math.min(...values);
    const max = Math.max(...values);
    const width = 760;
    const height = 260;
    const padding = 24;
    const graphWidth = width - padding * 2;
    const graphHeight = height - padding * 2;
    const spread = max - min || 1;

    const coords = values.map((value, index) => {
        const x = padding + (index * graphWidth) / Math.max(values.length - 1, 1);
        const y = padding + graphHeight - ((value - min) / spread) * graphHeight;
        return [x, y];
    });

    const linePath = coords.map(([x, y], index) => `${index === 0 ? "M" : "L"} ${x} ${y}`).join(" ");
    const areaPath = `${linePath} L ${coords[coords.length - 1][0]} ${height - padding} L ${coords[0][0]} ${height - padding} Z`;
    line.setAttribute("d", linePath);
    area.setAttribute("d", areaPath);
    points.innerHTML = coords.map(([x, y]) => `<circle cx="${x}" cy="${y}" r="3.5" class="chart-point"></circle>`).join("");

    byId("chart-start-label").textContent = formatDate(history[0].captured_at);
    byId("chart-end-label").textContent = formatDate(history[history.length - 1].captured_at);
}

function updateSummary(latest, history) {
    if (!latest || !history.length) {
        return;
    }
    const prices = history.map((item) => Number(item.close_price ?? item.price));
    const first = prices[0];
    const last = Number(latest.price);
    const change = last - first;
    const percent = first ? (change / first) * 100 : 0;
    const direction = change > 0 ? "Upward" : change < 0 ? "Downward" : "Flat";

    byId("metric-price").textContent = formatPrice(latest.price);
    byId("metric-time").textContent = `Updated ${formatDate(latest.captured_at)}`;
    byId("metric-direction").textContent = direction;
    byId("metric-change").textContent = `${change >= 0 ? "+" : ""}${formatPrice(change)} (${percent.toFixed(2)}%)`;
    byId("metric-low").textContent = formatPrice(Math.min(...prices));
    byId("metric-high").textContent = formatPrice(Math.max(...prices));
}

async function refreshWatchlist() {
    try {
        const data = await apiFetch("/watchlist");
        renderWatchlist(data);
        setStatus("Watchlist refreshed.");
    } catch (error) {
        setStatus(error.message, true);
    }
}

function bindDashboard() {
    const marketBtn = byId("load-market-btn");
    if (!marketBtn) {
        return;
    }

    marketBtn.addEventListener("click", async () => {
        const symbol = byId("symbol-input").value.trim();
        const interval = byId("interval-input").value;
        try {
            const [latest, history] = await Promise.all([
                apiFetch(`/price/${encodeURIComponent(symbol)}`),
                apiFetch(`/history/${encodeURIComponent(symbol)}?interval=${encodeURIComponent(interval)}&limit=20`),
            ]);
            updateSummary(latest, history);
            renderAnalysis(history);
            renderHistoryTable(history);
            renderChart(history);
            setStatus(`Loaded market data for ${symbol}.`);
        } catch (error) {
            setStatus(error.message, true);
        }
    });

    byId("watchlist-btn").addEventListener("click", async () => {
        const symbol = byId("symbol-input").value.trim();
        try {
            const data = await apiFetch("/watchlist", {
                method: "POST",
                body: JSON.stringify({ symbol }),
            });
            setStatus(data.message);
            await refreshWatchlist();
        } catch (error) {
            setStatus(error.message, true);
        }
    });

    byId("refresh-watchlist-btn").addEventListener("click", refreshWatchlist);

    const logoutBtn = byId("logout-btn");
    if (logoutBtn) {
        logoutBtn.addEventListener("click", async () => {
            try {
                const data = await apiFetch("/logout", { method: "POST" });
                localStorage.removeItem("trading_dashboard_token");
                state.token = "";
                window.location.href = data.redirect_url || "/login-page";
            } catch (error) {
                setStatus(error.message, true);
            }
        });
    }
}

bindRequestCodeForm();
bindSignupForm();
bindLoginForm();
bindDashboard();
