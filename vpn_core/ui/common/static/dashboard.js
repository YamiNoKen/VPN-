(() => {
  const root = document.documentElement;
  const button = document.getElementById("theme-toggle");
  const label = document.querySelector(".theme-label");
  const role = document.body.dataset.role;
  const navLinks = document.querySelectorAll(".nav-link");

  function applyTheme(theme) {
    const dark = theme === "dark";
    root.dataset.theme = theme;
    label.textContent = dark ? "Dark mode" : "Light mode";
    button.setAttribute("aria-pressed", String(!dark));
    button.setAttribute(
      "aria-label",
      dark ? "Switch to light mode" : "Switch to dark mode"
    );
    document.querySelector('meta[name="theme-color"]').content =
      dark ? "#0b1020" : "#f3f6fc";
  }

  const saved = localStorage.getItem("minivpn-theme");
  const preferred = window.matchMedia("(prefers-color-scheme: light)").matches
    ? "light" : "dark";
  applyTheme(saved || preferred);

  button.addEventListener("click", () => {
    const theme = root.dataset.theme === "dark" ? "light" : "dark";
    localStorage.setItem("minivpn-theme", theme);
    applyTheme(theme);
  });

  const navTargets = Array.from(navLinks)
    .map((link) => ({
      link,
      section: document.querySelector(link.getAttribute("href"))
    }))
    .filter((item) => item.section);

  navTargets.forEach(({ link, section }) => {
    link.addEventListener("click", (event) => {
      event.preventDefault();
      section.scrollIntoView({ behavior: "smooth", block: "start" });
      navTargets.forEach((item) => item.link.classList.remove("active"));
      link.classList.add("active");
      history.replaceState(null, "", link.getAttribute("href"));
    });
  });

  if ("IntersectionObserver" in window) {
    const sectionObserver = new IntersectionObserver((entries) => {
      const visible = entries
        .filter((entry) => entry.isIntersecting)
        .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
      if (!visible) return;
      navTargets.forEach(({ link, section }) => {
        link.classList.toggle("active", section === visible.target);
      });
    }, { rootMargin: "-20% 0px -60% 0px", threshold: [0, 0.15, 0.4] });

    navTargets.forEach(({ section }) => sectionObserver.observe(section));
  }

  function setText(id, value) {
    document.getElementById(id).textContent = value;
  }

  let previousStatus = null;

  function updateConnectionIndicator(rawStatus) {
    const status = String(rawStatus || "UNKNOWN").toUpperCase();
    const labels = {
      DISCONNECTED: "Disconnected",
      CONNECTING: "Connecting",
      CONNECTED: "Connected",
      INACTIVE: "Inactive",
      ERROR: "Error",
      STOPPED: "Stopped",
      LISTENING: "Listening",
      API_UNAVAILABLE: "API unavailable"
    };
    const indicator = document.getElementById("vpn-status");
    indicator.dataset.state = status;
    setText("vpn-status-text", labels[status] || status.replaceAll("_", " "));
    if (status !== previousStatus) {
      setText("state-observed", new Date().toLocaleTimeString());
      previousStatus = status;
    }
  }

  const controlFeedback = document.getElementById("control-feedback");
  const controlButtons = Array.from(
    document.querySelectorAll(".action-button")
  );

  function setControlFeedback(message, isError = false) {
    if (!controlFeedback) return;
    controlFeedback.textContent = message;
    controlFeedback.classList.toggle("control-error", isError);
  }

  function updateControlButtons(status) {
    if (role === "client") {
      const connected = status === "CONNECTED";
      const canDisconnect = ["CONNECTED", "INACTIVE", "ERROR"].includes(status);
      const busy = status === "CONNECTING";
      const connectButton = document.getElementById("connect-button");
      const disconnectButton = document.getElementById("disconnect-button");
      if (connectButton) connectButton.disabled = connected || busy;
      if (disconnectButton) disconnectButton.disabled = !canDisconnect || busy;
      return;
    }

    const active = ["LISTENING", "CONNECTED", "INACTIVE"].includes(status);
    const startButton = document.getElementById("start-button");
    const stopButton = document.getElementById("stop-button");
    if (startButton) startButton.disabled = active;
    if (stopButton) stopButton.disabled = !active && status !== "ERROR";
  }

  async function runControl(action, button) {
    if (!button || button.disabled) return;
    const originalText = button.textContent;
    controlButtons.forEach((item) => { item.disabled = true; });
    button.textContent = "Please wait…";
    setControlFeedback("Running " + action + "…");

    try {
      const response = await fetch("/api/control/" + action, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        cache: "no-store"
      });
      const result = await response.json();
      if (!response.ok) {
        throw new Error(result.error || "The action could not be completed.");
      }
      setControlFeedback(result.message || "Action completed.");
      await refresh();
    } catch (error) {
      setControlFeedback(error.message, true);
      await refresh();
    } finally {
      button.textContent = originalText;
      const apiState = document.getElementById("api-state").textContent;
      if (apiState === "Offline") {
        controlButtons.forEach((item) => { item.disabled = true; });
      } else {
        const status = document.getElementById("vpn-status").dataset.state;
        updateControlButtons(status);
      }
    }
  }

  [
    ["connect-button", "connect"],
    ["disconnect-button", "disconnect"],
    ["start-button", "start"],
    ["stop-button", "stop"]
  ].forEach(([buttonId, action]) => {
    const controlButton = document.getElementById(buttonId);
    if (controlButton) {
      controlButton.addEventListener("click", () => {
        runControl(action, controlButton);
      });
    }
  });

  const eventList = document.getElementById("event-list");
  const clearEventsButton = document.getElementById("clear-events");

  function renderEvents(events) {
    eventList.replaceChildren();
    if (!events.length) {
      const empty = document.createElement("p");
      empty.className = "empty-events";
      empty.textContent = "No events recorded yet.";
      eventList.appendChild(empty);
      return;
    }

    events.forEach((event) => {
      const row = document.createElement("div");
      row.className = "event-row";

      const time = document.createElement("time");
      time.className = "event-time";
      time.dateTime = event.timestamp;
      time.textContent = new Date(event.timestamp).toLocaleTimeString();

      const level = document.createElement("span");
      level.className = "event-level level-" +
        String(event.level || "INFO").toLowerCase();
      level.textContent = event.level || "INFO";

      const message = document.createElement("span");
      message.className = "event-message";
      message.textContent = event.message || "Unknown event";

      row.append(time, level, message);
      eventList.appendChild(row);
    });
  }

  async function refreshEvents() {
    try {
      const response = await fetch("/api/events", { cache: "no-store" });
      if (!response.ok) throw new Error("Event API unavailable");
      const data = await response.json();
      renderEvents(data.events || []);
    } catch (error) {
      eventList.textContent = "Could not load event history.";
    }
  }

  clearEventsButton.addEventListener("click", async () => {
    clearEventsButton.disabled = true;
    try {
      const response = await fetch("/api/events/clear", {
        method: "POST",
        cache: "no-store"
      });
      if (!response.ok) throw new Error("Could not clear event history.");
      await refreshEvents();
    } catch (error) {
      eventList.textContent = error.message;
    } finally {
      clearEventsButton.disabled = false;
    }
  });

  let previousTraffic = null;
  const trafficHistory = [];
  const historyLimit = 20;

  function updateTrafficChart(uploadRate, downloadRate) {
    trafficHistory.push({
      upload: Math.max(0, uploadRate),
      download: Math.max(0, downloadRate)
    });
    if (trafficHistory.length > historyLimit) {
      trafficHistory.shift();
    }

    const chartWidth = 652;
    const chartHeight = 165;
    const chartLeft = 48;
    const chartTop = 20;
    const maximum = Math.max(
      1024,
      ...trafficHistory.map((sample) => Math.max(sample.upload, sample.download))
    );
    const middle = maximum / 2;

    setText("chart-max-label", formatRate(maximum));
    setText("chart-mid-label", formatRate(middle));

    function makePoints(key) {
      return trafficHistory.map((sample, index) => {
        const historyPosition = historyLimit - trafficHistory.length + index;
        const x = chartLeft +
          (historyPosition / (historyLimit - 1)) * chartWidth;
        const y = chartTop + chartHeight -
          (sample[key] / maximum) * chartHeight;
        return x.toFixed(1) + "," + y.toFixed(1);
      }).join(" ");
    }

    document.getElementById("upload-line").setAttribute(
      "points", makePoints("upload")
    );
    document.getElementById("download-line").setAttribute(
      "points", makePoints("download")
    );
  }

  function formatBytes(value) {
    if (value === null || value === undefined) return "—";
    const number = Number(value);
    if (!Number.isFinite(number)) return "—";
    if (number < 1024) return number + " B";
    if (number < 1048576) return (number / 1024).toFixed(1) + " KB";
    return (number / 1048576).toFixed(2) + " MB";
  }

  function formatRate(value) {
    if (!Number.isFinite(value) || value < 0) return "—";
    if (value < 1024) return value.toFixed(0) + " B/s";
    if (value < 1048576) return (value / 1024).toFixed(1) + " KB/s";
    return (value / 1048576).toFixed(2) + " MB/s";
  }

  async function refresh() {
    try {
      const response = await fetch("/api/status", { cache: "no-store" });
      if (!response.ok) {
        throw new Error("Status API returned " + response.status);
      }
      const data = await response.json();
      const stats = data.stats || {};
      const health = data.health || {};
      setText("api-state", "Online");
      updateConnectionIndicator(data.status || "UNKNOWN");
      updateControlButtons(data.status || "UNKNOWN");
      setText(
        "status-caption",
        data.error ? data.error.message :
          (health.is_healthy ? "Authenticated session is active" :
            "No active forwarding session")
      );
      setText(
        "health-state",
        health.is_healthy ? "Healthy" : (health.status || "Unknown")
      );
      setText("packets-sent", stats.packets_sent ?? "—");
      setText("packets-received", stats.packets_received ?? "—");
      setText("bytes-sent", formatBytes(stats.bytes_sent));
      setText("bytes-received", formatBytes(stats.bytes_received));

      const now = performance.now();
      if (previousTraffic && now > previousTraffic.time) {
        const elapsed = (now - previousTraffic.time) / 1000;
        const upload = Math.max(
          0, (Number(stats.bytes_sent || 0) - previousTraffic.sent) / elapsed
        );
        const download = Math.max(
          0, (Number(stats.bytes_received || 0) - previousTraffic.received) / elapsed
        );
        setText("upload-rate", formatRate(upload));
        setText("download-rate", formatRate(download));
        updateTrafficChart(upload, download);
      } else {
        setText("upload-rate", "0 B/s");
        setText("download-rate", "0 B/s");
        updateTrafficChart(0, 0);
      }
      previousTraffic = {
        time: now,
        sent: Number(stats.bytes_sent || 0),
        received: Number(stats.bytes_received || 0)
      };
      setText("packets-rejected", stats.packets_rejected ?? "—");
      setText(
        "uptime",
        stats.uptime_seconds === undefined ? "—" :
          Number(stats.uptime_seconds).toFixed(1) + " s"
      );
      setText(
        "last-activity",
        health.last_activity ?
          new Date(health.last_activity * 1000).toLocaleTimeString() :
          "No packet activity yet"
      );
      setText(
        "message-title",
        data.error ? "Controller reported an error" : "Controller connected"
      );
      setText(
        "system-message",
        data.error ?
          data.error.type + ": " + data.error.message :
          role.charAt(0).toUpperCase() + role.slice(1) +
            " telemetry is read from the Python controller."
      );
      setText("last-updated", "Updated " + new Date().toLocaleTimeString());
      await refreshEvents();
    } catch (error) {
      previousTraffic = null;
      setText("upload-rate", "—");
      setText("download-rate", "—");
      setText("api-state", "Offline");
      updateConnectionIndicator("API_UNAVAILABLE");
      controlButtons.forEach((item) => { item.disabled = true; });
      setText("status-caption", "The status endpoint could not be reached.");
      setText("message-title", "Waiting for backend");
      setText("system-message", error.message);
      setText("last-updated", "Retrying automatically");
    }
  }

  refresh();
  window.setInterval(refresh, 3000);
})();
