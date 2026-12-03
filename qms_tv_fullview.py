import glob, os, re

style_block = """
<style id="QMS_TV_TOP_FULLVIEW">
  html, body {
    margin: 0 !important;
    padding: 0 !important;
    width: 100vw !important;
    height: 100vh !important;
    min-width: 100vw !important;
    min-height: 100vh !important;
    max-width: 100vw !important;
    max-height: 100vh !important;
    overflow: hidden !important;
    box-sizing: border-box !important;
  }
  body > *,
  main,
  .container,
  .container-fluid,
  .tv-wrapper,
  .tv-container,
  .tv-screen,
  .screen,
  .content {
    margin-top: 0 !important;
    padding-top: 0 !important;
    max-width: 100vw !important;
    width: 100vw !important;
  }
  #qmsTopFsBtn {
    position: fixed;
    top: 8px;
    right: 10px;
    z-index: 2147483647;
    padding: 6px 10px;
    font-size: 12px;
    font-weight: bold;
    border-radius: 6px;
    border: 1px solid rgba(255,255,255,0.35);
    background: rgba(0,0,0,0.75);
    color: #fff;
    cursor: pointer;
  }
</style>
"""

script_block = """
<script id="QMS_TV_TOP_FULLVIEW_JS">
(function() {
  var p = (window.location && window.location.pathname || "").toLowerCase();
  if (p.indexOf("/admin") === 0) return;

  function isFs() {
    return !!(document.fullscreenElement || document.webkitFullscreenElement || document.mozFullScreenElement);
  }

  function enterFs() {
    if (isFs()) return;
    var el = document.documentElement;
    var fn = el.requestFullscreen || el.webkitRequestFullscreen || el.mozRequestFullScreen || el.msRequestFullscreen;
    if (!fn) return;
    try {
      var r = fn.call(el);
      if (r && r.catch) r.catch(function(){});
    } catch (e) {}
  }

  function topNow() {
    try {
      window.scrollTo(0, 0);
      document.documentElement.scrollTop = 0;
      document.body.scrollTop = 0;
    } catch (e) {}
  }

  function init() {
    topNow();
    if (!document.getElementById("qmsTopFsBtn") && document.body) {
      var b = document.createElement("button");
      b.id = "qmsTopFsBtn";
      b.type = "button";
      b.textContent = "Full Screen";
      b.onclick = function() {
        if (!isFs()) enterFs();
        else {
          var ex = document.exitFullscreen || document.webkitExitFullscreen || document.mozCancelFullScreen;
          if (ex) {
            try { var r = ex.call(document); if (r && r.catch) r.catch(function(){}); } catch (e) {}
          }
        }
        topNow();
      };
      document.body.appendChild(b);
    }
    enterFs();
    document.addEventListener("pointerdown", function() {
      enterFs();
      topNow();
    }, { once: true });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
</script>
"""

targets = ("tv", "kiosk", "cover", "counter", "mini")
updated = []

for path in sorted(glob.glob("templates/**/*.html", recursive=True)):
    fname = os.path.basename(path).lower()
    if "admin" in fname:
        continue
    if not any(k in fname for k in targets):
        continue

    with open(path, "r", encoding="utf-8") as f:
        txt = f.read()

    txt = re.sub(r'<style[^>]*id="QMS_TV_TOP_FULLVIEW"[^>]*>.*?</style>\s*', "", txt, flags=re.S)
    txt = re.sub(r'<script[^>]*id="QMS_TV_TOP_FULLVIEW_JS"[^>]*>.*?</script>\s*', "", txt, flags=re.S)

    if "</head>" in txt:
        txt = txt.replace("</head>", style_block + "\n</head>", 1)
    else:
        txt = style_block + "\n" + txt

    if "</body>" in txt:
        txt = txt.replace("</body>", script_block + "\n</body>", 1)
    else:
        txt = txt + "\n" + script_block

    with open(path, "w", encoding="utf-8") as f:
        f.write(txt)
    updated.append(path)

print("Updated templates:", updated if updated else "NONE")
