/* AskMySite embeddable widget — vanilla JS, zero dependencies.
   Usage on any site:  <script src="https://YOUR-DOMAIN/widget.js"></script>
   The API base is inferred from the script's own src, so it "just works". */
(function () {
  var script = document.currentScript;
  var base = script ? new URL(script.src).origin : "";
  var API = base + "/ask";

  // ---- styles ----
  var css = `
  .ams-btn{position:fixed;bottom:24px;right:24px;width:60px;height:60px;border-radius:50%;
    background:linear-gradient(135deg,#0ea5e9,#0369a1);cursor:pointer;z-index:99999;
    display:flex;align-items:center;justify-content:center;
    box-shadow:0 8px 24px rgba(2,132,199,.45);transition:transform .2s ease, box-shadow .2s ease}
  .ams-btn:hover{transform:scale(1.07);box-shadow:0 10px 30px rgba(2,132,199,.55)}
  .ams-btn svg{width:28px;height:28px;fill:#fff}
  .ams-panel{position:fixed;bottom:96px;right:24px;width:380px;max-width:92vw;height:560px;max-height:78vh;
    background:#fff;border-radius:18px;z-index:99999;overflow:hidden;display:none;flex-direction:column;
    font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;
    box-shadow:0 20px 60px rgba(15,23,42,.28);
    transform:translateY(12px) scale(.98);opacity:0;transition:transform .22s ease, opacity .22s ease}
  .ams-panel.ams-open{display:flex;transform:translateY(0) scale(1);opacity:1}
  .ams-head{background:linear-gradient(135deg,#0c1a36,#0e7ec0);color:#fff;padding:16px 18px;display:flex;align-items:center;gap:12px}
  .ams-ava{width:38px;height:38px;border-radius:50%;background:rgba(255,255,255,.16);display:flex;align-items:center;justify-content:center;font-size:18px;flex:0 0 auto}
  .ams-ti{font-weight:700;font-size:15px;line-height:1.1}
  .ams-st{font-size:12px;opacity:.85;display:flex;align-items:center;gap:5px;margin-top:2px}
  .ams-dot{width:7px;height:7px;border-radius:50%;background:#34d399;display:inline-block}
  .ams-x{margin-left:auto;cursor:pointer;opacity:.8;font-size:20px;line-height:1;padding:4px}
  .ams-x:hover{opacity:1}
  .ams-log{flex:1;overflow-y:auto;padding:16px;background:#f7fafc}
  .ams-row{display:flex;margin:10px 0}
  .ams-row.u{justify-content:flex-end}
  .ams-msg{max-width:80%;padding:10px 13px;border-radius:14px;font-size:14px;line-height:1.5;
    box-shadow:0 1px 2px rgba(15,23,42,.06);white-space:pre-wrap;word-wrap:break-word}
  .ams-row.a .ams-msg{background:#fff;color:#0f172a;border-bottom-left-radius:4px}
  .ams-row.u .ams-msg{background:linear-gradient(135deg,#0ea5e9,#0369a1);color:#fff;border-bottom-right-radius:4px}
  .ams-msg a{color:#0284c7}
  .ams-type{display:inline-flex;gap:4px;padding:4px 2px}
  .ams-type span{width:7px;height:7px;border-radius:50%;background:#94a3b8;animation:amsB 1.2s infinite}
  .ams-type span:nth-child(2){animation-delay:.2s}
  .ams-type span:nth-child(3){animation-delay:.4s}
  @keyframes amsB{0%,60%,100%{opacity:.3;transform:translateY(0)}30%{opacity:1;transform:translateY(-3px)}}
  .ams-foot{display:flex;align-items:center;gap:8px;padding:12px;background:#fff;border-top:1px solid #eef2f7}
  .ams-in{flex:1;border:1px solid #dbe3ec;border-radius:22px;padding:11px 15px;font-size:14px;outline:none;font-family:inherit}
  .ams-in:focus{border-color:#0ea5e9;box-shadow:0 0 0 3px rgba(14,165,233,.15)}
  .ams-send{width:40px;height:40px;border:0;border-radius:50%;background:linear-gradient(135deg,#0ea5e9,#0369a1);
    color:#fff;cursor:pointer;display:flex;align-items:center;justify-content:center;flex:0 0 auto;transition:transform .15s}
  .ams-send:hover{transform:scale(1.06)}
  .ams-send svg{width:18px;height:18px;fill:#fff}
  .ams-cred{text-align:center;font-size:11px;color:#94a3b8;padding:6px 0 8px;background:#fff}
  `;
  var st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);

  var CHAT_ICON = '<svg viewBox="0 0 24 24"><path d="M12 3C6.5 3 2 6.8 2 11.5c0 2.3 1.1 4.4 2.9 5.9-.1 1-.5 2.4-1.4 3.4-.2.2 0 .6.3.5 1.9-.4 3.4-1.2 4.3-1.8 1.2.4 2.5.6 3.9.6 5.5 0 10-3.8 10-8.5S17.5 3 12 3z"/></svg>';
  var SEND_ICON = '<svg viewBox="0 0 24 24"><path d="M3.4 20.4 21 12 3.4 3.6 3 10l12 2-12 2z"/></svg>';

  var wrap = document.createElement("div");
  wrap.innerHTML =
    '<div class="ams-btn" id="amsBtn">' + CHAT_ICON + '</div>' +
    '<div class="ams-panel" id="amsPanel">' +
      '<div class="ams-head">' +
        '<div class="ams-ava">🤖</div>' +
        '<div><div class="ams-ti">Ask me anything</div>' +
        '<div class="ams-st"><span class="ams-dot"></span>Online · answers from this site</div></div>' +
        '<div class="ams-x" id="amsX">&times;</div>' +
      '</div>' +
      '<div class="ams-log" id="amsLog"></div>' +
      '<div class="ams-foot">' +
        '<input class="ams-in" id="amsIn" placeholder="Type your question...">' +
        '<button class="ams-send" id="amsSend">' + SEND_ICON + '</button>' +
      '</div>' +
      '<div class="ams-cred">Powered by AskMySite</div>' +
    '</div>';
  document.body.appendChild(wrap);

  var $ = function (id) { return document.getElementById(id); };
  var log = $("amsLog"), panel = $("amsPanel");

  function esc(s) { return s.replace(/&/g, "&amp;").replace(/</g, "&lt;"); }

  function bubble(role) {
    var row = document.createElement("div");
    row.className = "ams-row " + (role === "u" ? "u" : "a");
    var msg = document.createElement("div");
    msg.className = "ams-msg";
    row.appendChild(msg);
    log.appendChild(row);
    log.scrollTop = log.scrollHeight;
    return msg;
  }

  function greet() {
    var m = bubble("a");
    m.textContent = "Hi! Ask me anything about this site and I'll answer from its content.";
  }
  greet();

  function toggle(open) {
    if (open) { panel.classList.add("ams-open"); setTimeout(function(){ $("amsIn").focus(); }, 100); }
    else panel.classList.remove("ams-open");
  }
  $("amsBtn").onclick = function () { toggle(!panel.classList.contains("ams-open")); };
  $("amsX").onclick = function () { toggle(false); };

  async function send() {
    var inEl = $("amsIn");
    var q = inEl.value.trim();
    if (!q) return;
    inEl.value = "";
    bubble("u").textContent = q;

    var ans = bubble("a");
    ans.innerHTML = '<span class="ams-type"><span></span><span></span><span></span></span>';

    try {
      var res = await fetch(API, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: q }),
      });
      var reader = res.body.getReader();
      var dec = new TextDecoder();
      var text = "";
      while (true) {
        var r = await reader.read();
        if (r.done) break;
        text += dec.decode(r.value, { stream: true });
        ans.innerHTML = esc(text).replace(/\n/g, "<br>");
        log.scrollTop = log.scrollHeight;
      }
      if (!text) ans.textContent = "(no response)";
    } catch (e) {
      ans.textContent = "Connection error. Please try again.";
    }
  }

  $("amsSend").onclick = send;
  $("amsIn").addEventListener("keydown", function (e) { if (e.key === "Enter") send(); });
})();
