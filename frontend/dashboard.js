// Dashboard Controller for Kaggle Vibe Coder

let pollInterval = null;
let printedTimestamps = new Set();

function formatTime(isoString) {
    try {
        const d = new Date(isoString);
        return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    } catch (e) {
        return isoString;
    }
}

async function triggerPipeline() {
    const compInput = document.getElementById("comp-url");
    const runBtn = document.getElementById("btn-run");
    const competition = compInput.value.trim() || "titanic";
    
    runBtn.disabled = true;
    
    // Clear terminal console
    const consoleEl = document.getElementById("console");
    consoleEl.innerHTML = `<div class="terminal-line line-sys">[SYSTEM] Triggering pipeline run for '${competition}'...</div>`;
    printedTimestamps.clear();
    
    try {
        const response = await fetch("/api/run", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ competition: competition })
        });
        
        if (!response.ok) {
            const errData = await response.json();
            throw new Error(errData.detail || "Failed to trigger run");
        }
        
        // Immediate status update
        updateStatus();
    } catch (error) {
        consoleEl.innerHTML += `<div class="terminal-line line-sys" style="color: var(--danger)">[ERROR] Failed to start pipeline: ${error.message}</div>`;
        runBtn.disabled = false;
    }
}

async function updateStatus() {
    try {
        const response = await fetch("/api/status");
        if (!response.ok) return;
        
        const data = await response.json();
        const task = data.task;
        const session = data.session;
        
        // 1. Sync Button State & Status Text
        const runBtn = document.getElementById("btn-run");
        const statusText = document.getElementById("status-text");
        const statusPulse = document.getElementById("status-pulse");
        
        statusText.innerText = task.status.toUpperCase();
        
        // Reset classes
        statusPulse.className = "status-pulse";
        if (task.status === "running") {
            statusPulse.classList.add("running");
            runBtn.disabled = true;
        } else if (task.status === "completed") {
            statusPulse.classList.add("completed");
            runBtn.disabled = false;
        } else if (task.status === "failed") {
            statusPulse.classList.add("failed");
            runBtn.disabled = false;
        } else {
            runBtn.disabled = false;
        }
        
        // 2. Sync Node Pipeline Visual State
        const nodeData = document.getElementById("node-data");
        const nodeModel = document.getElementById("node-model");
        const nodeSubmit = document.getElementById("node-submit");
        const connectorFill = document.getElementById("connector-fill");
        
        // Reset nodes
        nodeData.className = "node";
        nodeModel.className = "node";
        nodeSubmit.className = "node";
        connectorFill.style.width = "0%";
        
        let activeAgent = null;
        
        // Heuristic: check last active agent in decisions
        if (session.decisions && session.decisions.length > 0) {
            const lastDecision = session.decisions[session.decisions.length - 1];
            activeAgent = lastDecision.agent;
        }
        
        if (task.status === "running") {
            if (activeAgent === "data_agent") {
                nodeData.classList.add("running");
                connectorFill.style.width = "15%";
            } else if (activeAgent === "model_agent") {
                nodeData.classList.add("completed");
                nodeModel.classList.add("running");
                connectorFill.style.width = "50%";
            } else if (activeAgent === "submit_agent") {
                nodeData.classList.add("completed");
                nodeModel.classList.add("completed");
                nodeSubmit.classList.add("running");
                connectorFill.style.width = "85%";
            }
        } else if (task.status === "completed") {
            nodeData.classList.add("completed");
            nodeModel.classList.add("completed");
            nodeSubmit.classList.add("completed");
            connectorFill.style.width = "100%";
        } else if (task.status === "failed") {
            // Highlight the one that failed
            if (activeAgent === "data_agent") {
                nodeData.classList.add("failed");
            } else if (activeAgent === "model_agent") {
                nodeData.classList.add("completed");
                nodeModel.classList.add("failed");
            } else if (activeAgent === "submit_agent") {
                nodeData.classList.add("completed");
                nodeModel.classList.add("completed");
                nodeSubmit.classList.add("failed");
            } else {
                nodeData.classList.add("failed");
            }
        }
        
        // 3. Render Session Timeline Logs
        const consoleEl = document.getElementById("console");
        if (session.timeline && session.timeline.length > 0) {
            session.timeline.forEach(event => {
                const uniqueKey = event.timestamp + "_" + event.message;
                if (!printedTimestamps.has(uniqueKey)) {
                    printedTimestamps.add(uniqueKey);
                    
                    let lineClass = "line-sys";
                    let prefix = "[SYSTEM]";
                    
                    if (event.type === "decision") {
                        lineClass = "line-decision";
                        prefix = `[DECISION - ${event.agent.toUpperCase()}]`;
                    } else if (event.type === "tool_call") {
                        lineClass = "line-tool";
                        prefix = `[TOOL - ${event.tool.toUpperCase()}]`;
                    }
                    
                    const timeStr = formatTime(event.timestamp);
                    const logLine = `<div class="terminal-line ${lineClass}">
                        <span style="color: #6b7280; font-size: 0.8rem;">${timeStr}</span> 
                        <strong>${prefix}</strong> ${event.message}
                    </div>`;
                    
                    consoleEl.innerHTML += logLine;
                }
            });
            // Auto scroll to bottom
            consoleEl.scrollTop = consoleEl.scrollHeight;
        }
        
        // 4. Sync Performance Metrics
        const accEl = document.getElementById("metric-accuracy");
        const bestAlgoEl = document.getElementById("metric-best-algo");
        const subEl = document.getElementById("metric-submission");
        
        if (task.accuracy) {
            accEl.innerText = `${(task.accuracy * 100).toFixed(2)}%`;
        } else {
            accEl.innerText = "-";
        }
        
        bestAlgoEl.innerText = task.best_model ? task.best_model.toUpperCase() : "-";
        
        if (task.status === "completed") {
            subEl.innerText = `submission_${task.competition}.csv`;
            subEl.style.color = "var(--success)";
        } else if (task.status === "failed") {
            subEl.innerText = "ERROR IN PIPELINE";
            subEl.style.color = "var(--danger)";
        } else {
            subEl.innerText = "-";
            subEl.style.color = "inherit";
        }
        
    } catch (e) {
        console.error("Error updating status:", e);
    }
}

async function updateAuditLogs() {
    try {
        const response = await fetch("/api/audit");
        if (!response.ok) return;
        
        const logs = await response.json();
        const tbody = document.getElementById("audit-table-body");
        
        if (logs.length === 0) {
            tbody.innerHTML = `<tr><td colspan="3" style="text-align: center; color: var(--text-muted);">No audit transactions recorded yet.</td></tr>`;
            return;
        }
        
        // Populate table from newest to oldest
        let html = "";
        logs.reverse().slice(0, 10).forEach(log => {
            const detailsStr = JSON.stringify(log.details);
            html += `<tr>
                <td style="color: var(--text-muted); white-space: nowrap;">${new Date(log.timestamp).toLocaleString()}</td>
                <td><span class="badge" style="background: rgba(16, 185, 129, 0.15); color: #34d399; border-color: rgba(16,185,129,0.3); font-family: monospace;">${log.event}</span></td>
                <td style="font-family: monospace; font-size: 0.8rem; max-width: 400px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title='${detailsStr}'>${detailsStr}</td>
            </tr>`;
        });
        
        tbody.innerHTML = html;
    } catch (e) {
        console.error("Error updating audit logs:", e);
    }
}

// Initial loads
updateStatus();
updateAuditLogs();

// Start regular intervals (poll every 1.5 seconds)
setInterval(updateStatus, 1500);
setInterval(updateAuditLogs, 3000);
