"use strict";

const vscode = require("vscode");
const http = require("http");
const net = require("net");
const fs = require("fs");
const path = require("path");
const { spawn, spawnSync } = require("child_process");

const PORT = 8765;
const BASE_URL = `http://127.0.0.1:${PORT}`;
let serverProcess = null;
let outputChannel = null;
let studioPanel = null;
let starting = null; // lượt mở máy chủ đang chạy: bấm 2 nút liền nhau thì dùng chung, không mở 2 máy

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

// null = máy chủ không trả lời; khác null = chữ JSON của /api/health đã đọc.
function readHealth(timeout = 1500) {
  return new Promise((resolve) => {
    const req = http.get(`${BASE_URL}/api/health`, { timeout }, (res) => {
      let body = "";
      res.on("data", (c) => (body += c));
      res.on("end", () => {
        try {
          resolve(res.statusCode === 200 ? JSON.parse(body) : null);
        } catch (e) {
          resolve(null);
        }
      });
    });
    req.on("error", () => resolve(null));
    req.on("timeout", () => {
      req.destroy();
      resolve(null);
    });
  });
}

async function checkServerHealth() {
  return (await readHealth()) !== null;
}

// Còn ai nghe cổng không (kể cả máy chủ đang treo, không trả lời health).
function portOpen() {
  return new Promise((resolve) => {
    const sock = net.connect({ host: "127.0.0.1", port: PORT });
    const done = (open) => {
      sock.destroy();
      resolve(open);
    };
    sock.setTimeout(1000, () => done(true));
    sock.once("connect", () => done(true));
    sock.once("error", () => done(false));
  });
}

// Chỉ tắt tiến trình do chính extension mở. Trả câu lỗi nếu cổng vẫn bận, chuỗi rỗng nếu đã trống.
async function stopOwnServer() {
  let health = await readHealth();
  if (!health && (await portOpen())) health = await readHealth(15000); // máy nặng thì trả lời chậm, đừng coi là rảnh
  if (health && health.busy) {
    return "App đang đọc giọng hoặc xuất video nên chưa khởi động lại. Đợi xong rồi bấm lại.";
  }
  if (serverProcess && !health && (await portOpen())) {
    const yes = "Vẫn khởi động lại";
    const pick = await vscode.window.showWarningMessage(
      "Máy chủ không trả lời nên không biết có đang đọc giọng hoặc xuất video không. Khởi động lại lúc đó là mất phần đang làm.",
      { modal: true },
      yes
    );
    if (pick !== yes) return "Chưa khởi động lại.";
  }
  if (serverProcess) {
    try {
      serverProcess.kill();
    } catch (e) {}
    serverProcess = null;
  }
  for (let i = 0; i < 20; i++) {
    if (!(await portOpen())) return "";
    await new Promise((r) => setTimeout(r, 250));
  }
  return `Chưa khởi động lại được: cổng ${PORT} vẫn do một máy chủ khác giữ (không phải VS Code mở, vd. cửa sổ chay_voice_studio). Hãy đóng cửa sổ đó rồi bấm lại.`;
}

function findVenvPython(studioDir) {
  const isWin = process.platform === "win32";
  const venvPy = isWin
    ? path.join(studioDir, ".venv", "Scripts", "python.exe")
    : path.join(studioDir, ".venv_unix", "bin", "python");

  if (fs.existsSync(venvPy)) {
    const probe = spawnSync(venvPy, ["-c", "import fastapi, uvicorn, httpx"], {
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
    const res = spawnSync(cand.cmd, [...cand.args, "-c", "import fastapi, uvicorn, httpx"], {
      windowsHide: true,
      timeout: 5000,
    });
    if (res.status === 0) {
      return cand;
    }
  }
  return null;
}

function ensureServerRunning(forceRestart = false) {
  if (starting && !forceRestart) return starting;
  const before = starting || Promise.resolve();
  const mine = before.catch(() => {}).then(() => startServer(forceRestart));
  starting = mine;
  const done = () => {
    if (starting === mine) starting = null;
  };
  mine.then(done, done);
  return mine;
}

async function startServer(forceRestart) {
  if (forceRestart) {
    const reason = await stopOwnServer();
    if (reason) return { ok: false, reason };
  }

  if (!forceRestart && (await checkServerHealth())) {
    return { ok: true, studioDir: resolveStudioDir() };
  }

  const studioDir = resolveStudioDir();
  if (!studioDir) {
    return { ok: false, reason: "Không tìm thấy thư mục ai-voice-studio chứa server.py." };
  }

  const env = { ...process.env };
  env.PYTHONUTF8 = "1"; // tên bài hát/video tiếng Việt: Python đọc ffmpeg bằng UTF-8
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
  const proc = spawn(cmd, args, {
    cwd: studioDir,
    env,
    windowsHide: true,
    stdio: ["ignore", "pipe", "pipe"],
  });

  serverProcess = proc;
  proc.stdout.on("data", (d) => log(d.toString().trim()));
  proc.stderr.on("data", (d) => log(d.toString().trim()));
  proc.on("error", (err) => log(`Backend server error: ${err.message}`));
  proc.on("exit", (code) => {
    log(`Backend server exited with code ${code}`);
    if (serverProcess === proc) serverProcess = null; // tiến trình cũ thoát muộn không được xóa tiến trình mới
  });

  for (let i = 0; i < 24; i++) {
    await new Promise((r) => setTimeout(r, 500));
    if (await checkServerHealth()) {
      return { ok: true, studioDir };
    }
    // Thoát mà cổng vẫn có người nghe: một máy chủ khác (vd. cửa sổ .bat) vừa mở trước, đợi nó sẵn sàng.
    if (proc.exitCode !== null && !(await portOpen())) {
      return { ok: false, studioDir, reason: "Máy chủ tắt ngay lúc khởi động. Xem khung Output «AI Voice Studio»." };
    }
  }

  return { ok: false, studioDir, reason: "Máy chủ khởi động quá lâu." };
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
    if (msg.action === "openExternal" && typeof msg.url === "string") {
      await vscode.env.openExternal(vscode.Uri.parse(msg.url));
    } else if (msg.action === "downloadUrl" && typeof msg.url === "string") {
      const targetUri = await vscode.window.showSaveDialog({
        defaultUri: vscode.Uri.file(msg.filename || "voice_output.wav"),
      });
      if (!targetUri) return;
      const buf = await downloadFromLocalhost(msg.url);
      await vscode.workspace.fs.writeFile(targetUri, buf);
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
  <iframe id="studioFrame" src="${targetUrl}" allow="autoplay"></iframe>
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

async function renderWebview(webview) {
  const status = await ensureServerRunning(false);
  if (status.ok) {
    webview.html = buildIframeHtml(`${BASE_URL}/?vscode=1&t=${Date.now()}`);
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
  // Thanh bên chỉ có các nút (viewsWelcome trong package.json), nên danh sách luôn rỗng.
  context.subscriptions.push(
    vscode.window.registerTreeDataProvider("aiVoiceStudio.homeView", {
      getTreeItem: (item) => item,
      getChildren: () => [],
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
        "Làm đẹp giọng",
        vscode.ViewColumn.One,
        { enableScripts: true, retainContextWhenHidden: true }
      );
      studioPanel.onDidDispose(() => {
        studioPanel = null;
      });
      studioPanel.webview.onDidReceiveMessage(async (msg) => {
        if (msg && msg.action === "retry") {
          await renderWebview(studioPanel.webview);
        } else {
          await handleWebviewMessage(msg);
        }
      });
      await renderWebview(studioPanel.webview);
    })
  );

  context.subscriptions.push(
    vscode.commands.registerCommand("aiVoiceStudio.restartServer", async () => {
      const status = await ensureServerRunning(true);
      if (status.ok) {
        vscode.window.showInformationMessage("AI Voice Studio: Đã khởi động lại máy chủ.");
        if (studioPanel) await renderWebview(studioPanel.webview);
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
