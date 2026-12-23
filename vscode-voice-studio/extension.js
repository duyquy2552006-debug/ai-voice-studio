"use strict";

const vscode = require("vscode");
const http = require("http");
const fs = require("fs");
const path = require("path");
const { spawn, spawnSync } = require("child_process");

const PORT = 8765;
const BASE_URL = `http://127.0.0.1:${PORT}`;
let serverProcess = null;
let outputChannel = null;
let studioPanel = null;
let sidebarView = null;

function log(msg) {
  if (!outputChannel) {
    outputChannel = vscode.window.createOutputChannel("AI Voice Studio");
  }
  outputChannel.appendLine(`[${new Date().toLocaleTimeString()}] ${msg}`);
}

function resolveStudioDir() {
  const cfgPath = (vscode.workspace.getConfiguration("aiVoiceStudio").get("projectPath") || "").trim();
  if (cfgPath && fs.existsSync(path.join(cfgPath, "server.py"))) {
    return cfgPath;
  }

  const folders = vscode.workspace.workspaceFolders || [];
  for (const folder of folders) {
    const candidate = folder.uri.fsPath;
    if (fs.existsSync(path.join(candidate, "server.py"))) {
      return candidate;
    }
  }

  try {
    const rootMetaPath = path.join(__dirname, "studio_root.json");
    if (fs.existsSync(rootMetaPath)) {
      const meta = JSON.parse(fs.readFileSync(rootMetaPath, "utf8"));
      if (meta.defaultPath && fs.existsSync(path.join(meta.defaultPath, "server.py"))) {
        return meta.defaultPath;
      }
    }
  } catch (e) {}

  return null;
}

function checkServerHealth() {
  return new Promise((resolve) => {
    const req = http.get(`${BASE_URL}/api/health`, { timeout: 1500 }, (res) => {
      res.resume();
      resolve(res.statusCode === 200);
    });
    req.on("error", () => resolve(false));
    req.on("timeout", () => {
      req.destroy();
      resolve(false);
    });
  });
}

function findVenvPython(studioDir) {
  const isWin = process.platform === "win32";
  const venvPy = isWin
    ? path.join(studioDir, ".venv", "Scripts", "python.exe")
    : path.join(studioDir, ".venv_unix", "bin", "python");

  if (fs.existsSync(venvPy)) {
    const probe = spawnSync(venvPy, ["-c", "import fastapi, uvicorn, edge_tts, httpx"], {
      cwd: studioDir,
      windowsHide: true,
      timeout: 5000,
    });
    if (probe.status === 0) {
      return venvPy;
    }
  }
  return null;
}

function findSystemPython() {
  const candidates =
    process.platform === "win32"
      ? [
          { cmd: "py", args: ["-3"] },
          { cmd: "python", args: [] },
        ]
      : [
          { cmd: "python3", args: [] },
          { cmd: "python", args: [] },
        ];

  for (const cand of candidates) {
    const res = spawnSync(cand.cmd, [...cand.args, "-c", "import fastapi, uvicorn, edge_tts, httpx"], {
      windowsHide: true,
      timeout: 5000,
    });
    if (res.status === 0) {
      return cand;
    }
  }
  return null;
}

async function ensureServerRunning(forceRestart = false) {
  if (forceRestart && serverProcess) {
    try {
      serverProcess.kill();
    } catch (e) {}
    serverProcess = null;
  }

  if (!forceRestart && (await checkServerHealth())) {
    return { ok: true, studioDir: resolveStudioDir() };
  }

  const studioDir = resolveStudioDir();
  if (!studioDir) {
    return { ok: false, reason: "Không tìm thấy thư mục ai-voice-studio chứa server.py." };
  }

  const env = { ...process.env };
  const binDir = path.join(studioDir, "bin");
  if (fs.existsSync(binDir)) {
    env.PATH = `${binDir}${path.delimiter}${env.PATH || ""}`;
  }

  let cmd = findVenvPython(studioDir);
  let args = ["-m", "uvicorn", "server:app", "--host", "127.0.0.1", "--port", String(PORT)];

  if (!cmd) {
    const sysPy = findSystemPython();
    if (sysPy) {
      cmd = sysPy.cmd;
      args = [...sysPy.args, ...args];
    }
  }

  if (!cmd) {
    return {
      ok: false,
      studioDir,
      reason:
        "Chưa tìm thấy môi trường Python đủ gói (.venv). Hãy chạy chay_voice_studio.bat (hoặc .sh) 1 lần để tự cài gói.",
    };
  }

  log(`Starting backend server in ${studioDir} using ${cmd}...`);
  serverProcess = spawn(cmd, args, {
    cwd: studioDir,
    env,
    windowsHide: true,
    stdio: ["ignore", "pipe", "pipe"],
  });

  serverProcess.stdout.on("data", (d) => log(d.toString().trim()));
  serverProcess.stderr.on("data", (d) => log(d.toString().trim()));
  serverProcess.on("exit", (code) => {
    log(`Backend server exited with code ${code}`);
    serverProcess = null;
  });

  for (let i = 0; i < 24; i++) {
    await new Promise((r) => setTimeout(r, 500));
    if (await checkServerHealth()) {
      return { ok: true, studioDir };
    }
  }

  return { ok: false, studioDir, reason: "Máy chủ DSP khởi động quá thời gian chờ." };
}

function downloadFromLocalhost(urlStr) {
  return new Promise((resolve, reject) => {
    http
      .get(urlStr, (res) => {
        if (res.statusCode !== 200) {
          reject(new Error(`HTTP ${res.statusCode}`));
          return;
        }
        const chunks = [];
        res.on("data", (c) => chunks.push(c));
        res.on("end", () => resolve(Buffer.concat(chunks)));
      })
      .on("error", reject);
  });
}

async function handleWebviewMessage(msg) {
  if (!msg || msg.type !== "ags-vscode") return;
  try {
    if (msg.action === "copy" && typeof msg.text === "string") {
      await vscode.env.clipboard.writeText(msg.text);
    } else if (msg.action === "openExternal" && typeof msg.url === "string") {
      await vscode.env.openExternal(vscode.Uri.parse(msg.url));
    } else if (msg.action === "openStudio") {
      await vscode.commands.executeCommand("aiVoiceStudio.openStudio");
    } else if (msg.action === "downloadUrl" && typeof msg.url === "string") {
      const targetUri = await vscode.window.showSaveDialog({
        defaultUri: vscode.Uri.file(msg.filename || "voice_output.wav"),
      });
      if (!targetUri) return;
      const buf = await downloadFromLocalhost(msg.url);
      await vscode.workspace.fs.writeFile(targetUri, buf);
      vscode.window.showInformationMessage(`Đã lưu file: ${path.basename(targetUri.fsPath)}`);
    } else if (msg.action === "saveTextFile" && typeof msg.content === "string") {
      const targetUri = await vscode.window.showSaveDialog({
        defaultUri: vscode.Uri.file(msg.filename || "export.json"),
      });
      if (!targetUri) return;
      await vscode.workspace.fs.writeFile(targetUri, Buffer.from(msg.content, "utf8"));
      vscode.window.showInformationMessage(`Đã lưu file: ${path.basename(targetUri.fsPath)}`);
    }
  } catch (err) {
    vscode.window.showErrorMessage(`AI Voice Studio: ${err.message}`);
  }
}

function buildIframeHtml(targetUrl) {
  return `<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta http-equiv="Content-Security-Policy" content="default-src 'none'; frame-src http://127.0.0.1:${PORT} http://localhost:${PORT}; style-src 'unsafe-inline'; script-src 'unsafe-inline';" />
  <style>
    html, body { margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; background: #0b0f17; }
    iframe { border: none; width: 100%; height: 100vh; display: block; }
  </style>
</head>
<body>
  <iframe id="studioFrame" src="${targetUrl}" allow="clipboard-read; clipboard-write; autoplay"></iframe>
  <script>
    const vscode = acquireVsCodeApi();
    window.addEventListener("message", (event) => {
      if (event.data && event.data.type === "ags-vscode") {
        vscode.postMessage(event.data);
      }
    });
  </script>
</body>
</html>`;
}

function buildFallbackErrorHtml(reason) {
  return `<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <style>
    body { font-family: "Segoe UI", sans-serif; padding: 18px; color: #e8eef9; background: #0b0f17; line-height: 1.5; }
    .box { background: #161e2e; border: 1px solid #263248; border-radius: 10px; padding: 14px; }
    button { background: #6366f1; color: #fff; border: none; border-radius: 6px; padding: 8px 12px; cursor: pointer; font-weight: 600; margin-top: 10px; }
  </style>
</head>
<body>
  <div class="box">
    <h3>🎙️ AI Voice Studio chưa kết nối được máy chủ</h3>
    <p>${reason}</p>
    <p>Hãy chạy <code>chay_voice_studio.bat</code> (Windows) hoặc <code>chay_voice_studio.sh</code> (Mac/Linux) một lần, hoặc cấu hình <code>aiVoiceStudio.projectPath</code> trong Settings.</p>
    <button onclick="vscode.postMessage({ type: 'ags-vscode', action: 'retry' })">🔄 Thử kết nối lại</button>
  </div>
  <script>
    const vscode = acquireVsCodeApi();
  </script>
</body>
</html>`;
}

async function renderWebview(webview, querySuffix) {
  const status = await ensureServerRunning(false);
  if (status.ok) {
    webview.html = buildIframeHtml(`${BASE_URL}/${querySuffix}&t=${Date.now()}`);
  } else {
    webview.html = buildFallbackErrorHtml(status.reason || "Chưa kết nối được 127.0.0.1:8765");
  }
}

function triggerProPopout(target) {
  const openInBrowser = () => {
    const urls = { gemini: "https://gemini.google.com/", claude: "https://claude.ai/", video: `${BASE_URL}/video.html` };
    vscode.env.openExternal(vscode.Uri.parse(urls[target] || "https://gemini.google.com/"));
  };
  const req = http.request(
    `${BASE_URL}/api/open-pro-window`,
    { method: "POST", headers: { "Content-Type": "application/json" } },
    (res) => {
      res.resume();
      if (res.statusCode >= 400) openInBrowser(); // máy chủ bản cũ chưa biết cửa sổ này
    }
  );
  req.on("error", openInBrowser);
  req.write(JSON.stringify({ target }));
  req.end();
}

function activate(context) {
  const provider = {
    async resolveWebviewView(webviewView) {
      sidebarView = webviewView;
      webviewView.webview.options = { enableScripts: true };
      webviewView.webview.onDidReceiveMessage(async (msg) => {
        if (msg && msg.action === "retry") {
          await renderWebview(webviewView.webview, "?view=chat&vscode=1");
        } else {
          await handleWebviewMessage(msg);
        }
      });
      await renderWebview(webviewView.webview, "?view=chat&vscode=1");
    },
  };

  context.subscriptions.push(
    vscode.window.registerWebviewViewProvider("aiVoiceStudio.chatView", provider, {
      webviewOptions: { retainContextWhenHidden: true },
    })
  );

  context.subscriptions.push(
    vscode.commands.registerCommand("aiVoiceStudio.openStudio", async () => {
      if (studioPanel) {
        studioPanel.reveal(vscode.ViewColumn.One);
        return;
      }
      studioPanel = vscode.window.createWebviewPanel(
        "aiVoiceStudioPanel",
        "AI Voice Studio (4 Tab)",
        vscode.ViewColumn.One,
        { enableScripts: true, retainContextWhenHidden: true }
      );
      studioPanel.onDidDispose(() => {
        studioPanel = null;
      });
      studioPanel.webview.onDidReceiveMessage(async (msg) => {
        if (msg && msg.action === "retry") {
          await renderWebview(studioPanel.webview, "?vscode=1");
        } else {
          await handleWebviewMessage(msg);
        }
      });
      await renderWebview(studioPanel.webview, "?vscode=1");
    })
  );

  context.subscriptions.push(
    vscode.commands.registerCommand("aiVoiceStudio.restartServer", async () => {
      const status = await ensureServerRunning(true);
      if (status.ok) {
        vscode.window.showInformationMessage("AI Voice Studio: Đã khởi động lại máy chủ DSP!");
        if (sidebarView) await renderWebview(sidebarView.webview, "?view=chat&vscode=1");
        if (studioPanel) await renderWebview(studioPanel.webview, "?vscode=1");
      } else {
        vscode.window.showErrorMessage(status.reason || "Không khởi động lại được máy chủ.");
      }
    })
  );

  // Phòng video cần micro, VS Code chặn micro trong khung của nó → mở cửa sổ Edge riêng.
  context.subscriptions.push(
    vscode.commands.registerCommand("aiVoiceStudio.openVideo", async () => {
      const status = await ensureServerRunning();
      if (status.ok) triggerProPopout("video");
      else vscode.window.showErrorMessage(status.reason || "Không khởi động được máy chủ.");
    })
  );
  context.subscriptions.push(
    vscode.commands.registerCommand("aiVoiceStudio.openGeminiApp", () => triggerProPopout("gemini"))
  );
  context.subscriptions.push(
    vscode.commands.registerCommand("aiVoiceStudio.openClaudeApp", () => triggerProPopout("claude"))
  );
}

function deactivate() {
  if (serverProcess) {
    try {
      serverProcess.kill();
    } catch (e) {}
    serverProcess = null;
  }
}

module.exports = { activate, deactivate };
