/* AskMySite embeddable widget.
   Usage on any site:  <script src="https://YOUR-DOMAIN/widget.js"></script>
   The API base is inferred from the script's own src, so it "just works". */
(function () {
  var script = document.currentScript;
  var base = script ? new URL(script.src).origin : "";
  var API = base + "/ask";

  var ACCENT = "#0ea5e9";
  var wrap = document.createElement("div");
  wrap.innerHTML =
    '<div id="amsBtn" style="position:fixed;bottom:20px;right:20px;width:56px;height:56px;border-radius:50%;background:' + ACCENT + ';color:#fff;display:flex;align-items:center;justify-content:center;cursor:pointer;font-size:24px;z-index:99999;box-shadow:0 6px 20px rgba(0,0,0,.25)">💬</div>' +
    '<div id="amsPanel" style="display:none;position:fixed;bottom:90px;right:20px;width:340px;max-width:92vw;height:470px;background:#fff;border-radius:14px;box-shadow:0 12px 48px rgba(0,0,0,.22);z-index:99999;overflow:hidden;font-family:system-ui,sans-serif">' +
      '<div style="background:' + ACCENT + ';color:#fff;padding:14px;font-weight:600">Ask me anything</div>' +
      '<div id="amsLog" style="height:340px;overflow:auto;padding:14px;font-size:14px;line-height:1.45;color:#111"></div>' +
      '<div style="display:flex;border-top:1px solid #eee">' +
        '<input id="amsIn" placeholder="Type your question..." style="flex:1;border:0;padding:13px;outline:none;font-size:14px">' +
        '<button id="amsSend" style="border:0;background:' + ACCENT + ';color:#fff;padding:0 18px;cursor:pointer;font-weight:600">Send</button>' +
      '</div>' +
    '</div>';
  document.body.appendChild(wrap);

  var $ = function (id) { return document.getElementById(id); };
  var log = $("amsLog");

  function add(role, html) {
    var d = document.createElement("div");
    d.style.margin = "8px 0";
    d.innerHTML = '<b style="color:' + (role === "You" ? "#555" : ACCENT) + '">' + role + ":</b> " + html;
    log.appendChild(d);
    log.scrollTop = log.scrollHeight;
    return d;
  }

  add("AI", "Hi! Ask me anything about this site.");

  $("amsBtn").onclick = function () {
    var p = $("amsPanel");
    p.style.display = p.style.display === "none" ? "block" : "none";
    if (p.style.display === "block") $("amsIn").focus();
  };

  async function send() {
    var q = $("amsIn").value.trim();
    if (!q) return;
    $("amsIn").value = "";
    add("You", q.replace(/</g, "&lt;"));
    var bubble = add("AI", "");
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
        bubble.innerHTML = '<b style="color:' + ACCENT + '">AI:</b> ' + text.replace(/</g, "&lt;").replace(/\n/g, "<br>");
        log.scrollTop = log.scrollHeight;
      }
    } catch (e) {
      bubble.innerHTML += " <i>(connection error)</i>";
    }
  }

  $("amsSend").onclick = send;
  $("amsIn").addEventListener("keydown", function (e) { if (e.key === "Enter") send(); });
})();
