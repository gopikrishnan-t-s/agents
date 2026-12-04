const chatForm = document.getElementById("chat-form");
const userInput = document.getElementById("user-input");
const teamSelect = document.getElementById("team-select");
const chatContainer = document.getElementById("chat-container");
const homeScreen = document.getElementById("home-screen");
const topTitleBar = document.getElementById("top-title-bar");
const newChatBtn = document.getElementById("new-chat-btn");
const mainContainer = document.querySelector(".main-container");

const AGENT_SVG = `<svg viewBox="0 0 24 24" width="20" height="20"><path d="M12 2a2 2 0 0 1 2 2c0 .74-.4 1.39-1 1.73V7h1a7 7 0 0 1 7 7h1a1 1 0 0 1 1 1v3a1 1 0 0 1-1 1h-1v1a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-1H2a1 1 0 0 1-1-1v-3a1 1 0 0 1 1-1h1a7 7 0 0 1 7-7h1V5.73c-.6-.34-1-.99-1-1.73a2 2 0 0 1 2-2M7.5 13A1.5 1.5 0 0 0 6 14.5 1.5 1.5 0 0 0 7.5 16 1.5 1.5 0 0 0 9 14.5 1.5 1.5 0 0 0 7.5 13m9 0a1.5 1.5 0 0 0-1.5 1.5 1.5 1.5 0 0 0 1.5 1.5 1.5 1.5 0 0 0 1.5-1.5 1.5 1.5 0 0 0-1.5-1.5Z"/></svg>`;
const USER_SVG = `<svg viewBox="0 0 24 24" width="20" height="20"><path d="M12 4a4 4 0 0 1 4 4 4 4 0 0 1-4 4 4 4 0 0 1-4-4 4 4 0 0 1 4-4m0 10c4.42 0 8 1.79 8 4v2H4v-2c0-2.21 3.58-4 8-4Z"/></svg>`;

// 1. Load Available Teams on Startup
async function loadTeams() {
    try {
        const res = await fetch("/api/teams");
        const data = await res.json();
        teamSelect.innerHTML = data.teams
            .map(t => `<option value="${t}">${t}</option>`)
            .join("");
    } catch (e) {
        console.error("Failed to load teams:", e);
    }
}
loadTeams();

// Helper to convert [LOCAL_IMAGE: ./assets/...] tags into <img> elements
function formatResponseWithImages(rawText) {
    const withImages = rawText.replace(/\[LOCAL_IMAGE:\s*(.*?)\]/g, (match, imgPath) => {
        const cleanPath = imgPath.trim().replace(/^\.?\//, "/");
        return `\n\n<img src="${cleanPath}" class="runbook-img" alt="Runbook Diagram" />\n\n`;
    });
    return marked.parse(withImages);
}

// Fixed function evaluating template literal strings correctly
function appendMessage(role, htmlContent) {
    const row = document.createElement("div");
    row.className = `message-row ${role}`;
    
    const avatarClass = role === "assistant" ? "agent-avatar" : "user-avatar";
    const svgIcon = role === "assistant" ? AGENT_SVG : USER_SVG;

    // Outer backticks evaluated correctly!
    row.innerHTML = `
        <div class="avatar ${avatarClass}">${svgIcon}</div>
        <div class="bubble liquid-glass">${htmlContent}</div>
    `;
    
    chatContainer.appendChild(row);
    mainContainer.scrollTop = mainContainer.scrollHeight;
    return row.querySelector(".bubble");
}

// 2. Handle Query Submission
chatForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const query = userInput.value.trim();
    if (!query) return;

    const selectedTeam = teamSelect.value;
    userInput.value = "";

    // Toggle viewport transition
    homeScreen.classList.add("hidden");
    topTitleBar.classList.remove("hidden");

    // Render User Bubble
    appendMessage("user", `<p>${query}</p>`);

    // Create Assistant Bubble Placeholder
    const assistantBubble = appendMessage("assistant", `<p><em>Searching runbooks...</em></p>`);
    let accumulatedMarkdown = "";
    let diagnosticsHtml = "";

    try {
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ query, team: selectedTeam })
        });

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";

        while (true) {
            const { value, done } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });

            const lines = buffer.split("\n");
            buffer = lines.pop();

            for (const line of lines) {
                if (!line.trim()) continue;
                const event = JSON.parse(line);

                if (event.type === "error") {
                    assistantBubble.innerHTML = `<p>${event.content}</p>`;
                } else if (event.type === "meta") {
                    const sourcesList = event.sources
                        .map(s => `<div>• <b>${s.filename}</b> (${s.source})</div>`)
                        .join("");
                    diagnosticsHtml = `
                        <details class="diagnostics-dropdown">
                            <summary>⚡ Diagnostics & Retrieved Sources</summary>
                            <div class="diag-metrics">
                                ✅ Retrieved ${event.count} context sources (${event.team}) in <b>${event.search_time}s</b>
                                ${sourcesList}
                            </div>
                        </details>
                    `;
                } else if (event.type === "token") {
                    accumulatedMarkdown += event.content;
                    assistantBubble.innerHTML = formatResponseWithImages(accumulatedMarkdown) + diagnosticsHtml;
                    mainContainer.scrollTop = mainContainer.scrollHeight;
                } else if (event.type === "done") {
                    assistantBubble.innerHTML = formatResponseWithImages(accumulatedMarkdown) + diagnosticsHtml;
                }
            }
        }
    } catch (err) {
        assistantBubble.innerHTML = `<p style="color:#E8FF3A;">⚠️ Error connecting to backend or Ollama service.</p>`;
    }
});

// 3. New Chat Button: Reset to Home Screen with updated greeting
newChatBtn.addEventListener("click", () => {
    homeScreen.classList.remove("hidden");
    topTitleBar.classList.add("hidden");
    chatContainer.innerHTML = `
        <div class="message-row assistant">
            <div class="avatar agent-avatar">${AGENT_SVG}</div>
            <div class="bubble liquid-glass"><p>Hello there 👋. How can I help you</p></div>
        </div>
    `;
});