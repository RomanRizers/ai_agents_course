(() => {
    const SESSION_KEY = "agent_session_id";

    function getSessionId() {
        let id = localStorage.getItem(SESSION_KEY);
        if (!id) {
            id = crypto.randomUUID();
            localStorage.setItem(SESSION_KEY, id);
        }
        return id;
    }

    const sessionId = getSessionId();

    const form = document.getElementById("chat-form");
    const textarea = document.getElementById("query-input");
    const btnSend = document.getElementById("btn-send");
    const btnClear = document.getElementById("btn-clear");
    const chatPanel = document.getElementById("chat-panel");
    const thinkPanel = document.getElementById("think-panel");
    const chatEmpty = document.getElementById("chat-empty");
    const thinkEmpty = document.getElementById("think-empty");

    let activeSource = null;

    function escapeHtml(str) {
        return str
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
            .replace(/\*(.*?)\*/g, "<em>$1</em>");
    }

    function scrollBottom(el) {
        el.scrollTop = el.scrollHeight;
    }

    function addChatMessage(role, content) {
        chatEmpty.style.display = "none";

        const wrap = document.createElement("div");
        wrap.className = `message ${role}`;

        const label = document.createElement("div");
        label.className = "msg-label";
        label.textContent = role === "user" ? "Вы" : "Ассистент";

        const bubble = document.createElement("div");
        bubble.className = "bubble";
        bubble.innerHTML = escapeHtml(content);

        wrap.appendChild(label);
        wrap.appendChild(bubble);
        chatPanel.appendChild(wrap);
        scrollBottom(chatPanel);
        return bubble;
    }

    function addThinkStep(type, content, toolName) {
        thinkEmpty.style.display = "none";

        const step = document.createElement("div");
        step.className = `step ${type}`;

        const label = document.createElement("div");
        label.className = "step-label";

        const body = document.createElement("div");
        body.className = "step-body";

        if (type === "thought") {
            label.textContent = "Мысль";
            body.innerHTML = escapeHtml(content);
        } else if (type === "tool_call") {
            label.textContent = "Вызов инструмента";
            const badge = document.createElement("div");
            badge.className = "tool-name";
            badge.textContent = toolName || "инструмент";
            body.appendChild(badge);
            if (content) {
                const p = document.createElement("div");
                p.innerHTML = escapeHtml(content);
                body.appendChild(p);
            }
        } else if (type === "observation") {
            label.textContent = "Результат";
            body.innerHTML = escapeHtml(content.length > 400 ? content.slice(0, 400) + "..." : content);
        } else if (type === "final_answer") {
            label.textContent = "Финальный ответ";
            body.innerHTML = escapeHtml(content);
        } else if (type === "error") {
            label.textContent = "Ошибка";
            body.innerHTML = escapeHtml(content);
        }

        step.appendChild(label);
        step.appendChild(body);
        thinkPanel.appendChild(step);
        scrollBottom(thinkPanel);
    }

    function addSpinner(text) {
        const row = document.createElement("div");
        row.className = "spinner-row";
        row.id = "spinner";
        row.innerHTML = `<div class="spinner"></div><span>${text}</span>`;
        thinkPanel.appendChild(row);
        scrollBottom(thinkPanel);
    }

    function removeSpinner() {
        const sp = document.getElementById("spinner");
        if (sp) sp.remove();
    }

    function clearThinkPanel() {
        thinkPanel.innerHTML = "";
        thinkEmpty.style.display = "";
        thinkPanel.appendChild(thinkEmpty);
    }

    function setLoading(loading) {
        btnSend.disabled = loading;
        textarea.disabled = loading;
        btnClear.disabled = loading;
        btnSend.textContent = loading ? "Думает..." : "Отправить";
    }

    function submitQuery(query) {
        if (!query.trim()) return;

        clearThinkPanel();
        addChatMessage("user", query);
        setLoading(true);
        addSpinner("Агент думает...");

        if (activeSource) {
            activeSource.close();
            activeSource = null;
        }

        const url = `/stream?query=${encodeURIComponent(query)}&session_id=${encodeURIComponent(sessionId)}`;
        const es = new EventSource(url);
        activeSource = es;

        es.onmessage = (event) => {
            removeSpinner();
            let data;
            try { data = JSON.parse(event.data); } catch { return; }

            const { type, content, tool_name } = data;
            addThinkStep(type, content, tool_name);

            if (type === "final_answer") {
                addChatMessage("assistant", content);
                es.close();
                activeSource = null;
                setLoading(false);
            } else if (type === "error") {
                addChatMessage("assistant", "Произошла ошибка: " + content);
                es.close();
                activeSource = null;
                setLoading(false);
            } else {
                addSpinner("Продолжает рассуждение...");
            }
        };

        es.onerror = () => {
            removeSpinner();
            if (activeSource) {
                es.close();
                activeSource = null;
            }
            setLoading(false);
        };
    }

    form.addEventListener("submit", (e) => {
        e.preventDefault();
        const query = textarea.value.trim();
        if (!query) return;
        textarea.value = "";
        textarea.style.height = "44px";
        submitQuery(query);
    });

    textarea.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            form.dispatchEvent(new Event("submit"));
        }
    });

    textarea.addEventListener("input", () => {
        textarea.style.height = "44px";
        textarea.style.height = Math.min(textarea.scrollHeight, 120) + "px";
    });

    btnClear.addEventListener("click", async () => {
        if (!confirm("Очистить историю диалога?")) return;
        await fetch(`/clear?session_id=${encodeURIComponent(sessionId)}`, { method: "POST" });
        chatPanel.innerHTML = "";
        chatPanel.appendChild(chatEmpty);
        chatEmpty.style.display = "";
        clearThinkPanel();
    });
})();
