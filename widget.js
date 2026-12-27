(function () {
  const API_URL = "https://chembridge-bot.onrender.com/chat";

  const wrapper = document.createElement("div");
  wrapper.innerHTML = `
    <div id="cb-ai-btn" style="position:fixed;bottom:20px;left:20px;background:#0f172a;color:#fff;border:1px solid #10b981;padding:12px 18px;border-radius:9999px;cursor:pointer;font-family:system-ui,sans-serif;font-weight:600;font-size:14px;box-shadow:0 8px 20px rgba(0,0,0,0.25);z-index:9999;display:flex;align-items:center;gap:8px;">
      <span style="color:#10b981;">●</span> Ask Chembridge AI
    </div>

    <div id="cb-ai-box" style="display:none;position:fixed;bottom:76px;left:20px;width:360px;max-width:90vw;height:490px;background:#0f172a;color:#f8fafc;border:1px solid #334155;border-radius:16px;box-shadow:0 12px 32px rgba(0,0,0,0.35);flex-direction:column;font-family:system-ui,sans-serif;z-index:9999;overflow:hidden;">
      <div style="background:#1e293b;padding:14px 16px;border-bottom:1px solid #334155;display:flex;justify-content:space-between;align-items:center;">
        <div>
          <div style="font-weight:700;font-size:15px;">Chembridge AI Tutor</div>
          <div style="font-size:11px;color:#94a3b8;">IGCSE · O Level · AS · A2 Chemistry</div>
        </div>
        <span id="cb-ai-close" style="cursor:pointer;color:#94a3b8;font-size:18px;">✕</span>
      </div>

      <div style="background:#1e293b;padding:8px 16px;border-bottom:1px solid #334155;display:flex;align-items:center;gap:8px;font-size:12px;">
        <label for="cb-level" style="color:#94a3b8;">Syllabus:</label>
        <select id="cb-level" style="flex:1;background:#0f172a;color:#f8fafc;border:1px solid #334155;border-radius:6px;padding:4px 8px;font-size:12px;outline:none;">
          <option value="ALL">All Levels (0620 / 5070 / 9701)</option>
          <option value="IGCSE 0620">IGCSE Chemistry (0620)</option>
          <option value="O-Level 5070">O Level Chemistry (5070)</option>
          <option value="AS/A2 Level 9701">AS & A2 Chemistry (9701)</option>
        </select>
      </div>

      <div id="cb-ai-msgs" style="flex:1;padding:14px;overflow-y:auto;font-size:13.5px;line-height:1.5;display:flex;flex-direction:column;gap:10px;">
        <div style="background:#1e293b;padding:10px 12px;border-radius:10px;border:1px solid #334155;">
          Assalam-o-Alaikum! Pick your syllabus above and ask me any Cambridge Chemistry question.
        </div>
      </div>

      <div style="display:flex;border-top:1px solid #334155;padding:10px;background:#1e293b;gap:8px;">
        <input id="cb-ai-in" type="text" placeholder="e.g. Conditions for esterification..." style="flex:1;background:#0f172a;color:#fff;border:1px solid #334155;border-radius:8px;padding:9px 12px;font-size:13px;outline:none;" />
        <button id="cb-ai-send" style="background:#10b981;color:#0f172a;font-weight:700;border:none;border-radius:8px;padding:0 14px;cursor:pointer;">Send</button>
      </div>
    </div>
  `;
  document.body.appendChild(wrapper);

  const btn = document.getElementById("cb-ai-btn");
  const box = document.getElementById("cb-ai-box");
  const msgs = document.getElementById("cb-ai-msgs");
  const input = document.getElementById("cb-ai-in");
  const levelSelect = document.getElementById("cb-level");

  btn.onclick = () => (box.style.display = box.style.display === "none" ? "flex" : "none");
  document.getElementById("cb-ai-close").onclick = () => (box.style.display = "none");

      function formatReply(text) {
    let html = text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");

    // 1. Convert Markdown tables to clean HTML tables
    html = html.replace(
      /(^\|.+\|\r?\n\|[\s:|-]+\|\r?\n(?:\|.+\|\r?\n?)+)/gm,
      (table) => {
        const rows = table.trim().split(/\r?\n/).filter((r) => !/^\|[\s:|-]+\|$/.test(r));
        const renderRow = (row, tag) =>
          "<tr>" +
          row
            .slice(1, -1)
            .split("|")
            .map(
              (cell) =>
                `<${tag} style="border:1px solid #475569;padding:5px 7px;text-align:left;vertical-align:top;">${cell.trim()}</${tag}>`
            )
            .join("") +
          "</tr>";
        const [header, ...body] = rows;
        return `<div style="overflow-x:auto;margin:6px 0;"><table style="border-collapse:collapse;width:100%;font-size:12px;">${renderRow(header, "th")}${body.map((r) => renderRow(r, "td")).join("")}</table></div>`;
      }
    );

    // 2. Headings, horizontal rules, and bullet points FIRST (before italics!)
    html = html
      .replace(/^### (.+)$/gm, '<div style="font-weight:700;font-size:14px;color:#10b981;margin:8px 0 4px;">$1</div>')
      .replace(/^## (.+)$/gm, '<div style="font-weight:700;font-size:15px;color:#10b981;margin:8px 0 4px;">$1</div>')
      .replace(/^---+$/gm, '<hr style="border:none;border-top:1px solid #334155;margin:8px 0;">')
      .replace(/^[ \t]*[*-] (.+)$/gm, '<div style="padding-left:12px;text-indent:-8px;margin:2px 0;">• $1</div>');

    // 3. Bold, italic (single-line only so it never spans bullets), and simple inline math ($M_r$)
    return html
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/(?<!\*)\*([^*\n]+?)\*(?!\*)/g, "<em>$1</em>")
      .replace(/\$([^$]+)\$/g, "$1");
  }



  
  async function send() {
    const text = input.value.trim();
    if (!text) return;

    msgs.innerHTML += `<div style="align-self:flex-end;background:#10b981;color:#0f172a;font-weight:500;padding:8px 12px;border-radius:10px;max-width:85%;">${text}</div>`;
    input.value = "";
    const loadingId = "cb-load-" + Date.now();
    msgs.innerHTML += `<div id="${loadingId}" style="background:#1e293b;color:#94a3b8;padding:8px 12px;border-radius:10px;max-width:85%;font-style:italic;">Checking CAIE notes...</div>`;
    msgs.scrollTop = msgs.scrollHeight;

    try {
      const res = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, level: levelSelect.value })
      });
      const data = await res.json();
      document.getElementById(loadingId).remove();
          msgs.innerHTML += `<div style="background:#1e293b;padding:10px 12px;border-radius:10px;border:1px solid #334155;max-width:90%;white-space:pre-wrap;">${formatReply(data.reply)}</div>`;
} catch (e) {
      document.getElementById(loadingId).innerText = "Connection error. Please try again.";
    }
    msgs.scrollTop = msgs.scrollHeight;
  }

  document.getElementById("cb-ai-send").onclick = send;
  input.onkeypress = (e) => { if (e.key === "Enter") send(); };
})();
