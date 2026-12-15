from pathlib import Path

html_path = Path("build/web/index.html")

html = html_path.read_text(encoding="utf-8")

html = html.replace(
    'platform.document.body.style.background = "#7f7f7f"',
    'platform.document.body.style.background = "#101822"'
)

layout = """
<style>
    html, body {
        width: 100%;
        height: 100%;
        margin: 0;
        padding: 0;
        overflow: hidden;
        background: #101822 !important;
    }

    #canvas {
        position: fixed !important;
        width: min(100vw, 177.7778vh) !important;
        height: min(100vh, 56.25vw) !important;
        top: 50% !important;
        left: 50% !important;
        right: auto !important;
        bottom: auto !important;
        transform: translate(-50%, -50%);
        margin: 0 !important;
        padding: 0 !important;
        border: none !important;
    }

    #fullscreen-toggle {
        position: fixed;
        right: 14px;
        top: 14px;
        z-index: 99999;
        padding: 10px 16px;
        background: rgba(16, 24, 34, 0.85);
        color: #e5ba69;
        border: 1px solid #e5ba69;
        border-radius: 4px;
        font: bold 12px Arial, sans-serif;
        letter-spacing: 1px;
        cursor: pointer;
        opacity: 0.65;
        transition: opacity 0.2s;
    }

    #fullscreen-toggle:hover {
        opacity: 1;
    }

    #infobox {
        background: #101822 !important;
        color: #e5ba69 !important;
        border: 1px solid #e5ba69;
        border-radius: 6px;
    }
</style>
"""

fullscreen = """
<button id="fullscreen-toggle">
    FULLSCREEN
</button>

<script>
    const fullscreenButton =
        document.getElementById("fullscreen-toggle");

    fullscreenButton.addEventListener("click", async () => {
        try {
            if (document.fullscreenElement) {
                await document.exitFullscreen();
            } else if (document.documentElement.requestFullscreen) {
                await document.documentElement.requestFullscreen();
            }
        } catch (error) {
            console.warn("Fullscreen unavailable:", error);
        }

        document.getElementById("canvas").focus();
    });

    document.addEventListener("fullscreenchange", () => {
        fullscreenButton.textContent =
            document.fullscreenElement
                ? "EXIT FULLSCREEN"
                : "FULLSCREEN";
    });

    if (!document.fullscreenEnabled) {
        fullscreenButton.hidden = true;
    }
</script>
"""

if 'id="fullscreen-toggle"' not in html:
    html = html.replace("</head>", layout + "</head>", 1)
    html = html.replace("</body>", fullscreen + "</body>", 1)

html_path.write_text(html, encoding="utf-8")

print("Campus Capers browser layout updated.")