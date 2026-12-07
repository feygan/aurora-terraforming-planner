using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Forms;
[assembly: System.Reflection.AssemblyTitle("Aurora Terraforming Planner")]
[assembly: System.Reflection.AssemblyProduct("Aurora Terraforming Planner")]
[assembly: System.Reflection.AssemblyDescription("Offline Aurora 4X terraforming forecasts")]
[assembly: System.Reflection.AssemblyVersion("1.1.1.0")]
[assembly: System.Reflection.AssemblyFileVersion("1.1.1.0")]
[assembly: System.Reflection.AssemblyInformationalVersion("1.1.1")]

internal sealed class LocalPlanner : IDisposable {
    private const string GuideFile = "Aurora-Terraforming-Planner-v1.1.1-User-Guide.pdf";
    private readonly string root;
    private readonly string secret;
    private readonly TcpListener listener = new TcpListener(IPAddress.Loopback, 0);
    private readonly object workerLock = new object();
    private readonly object lifecycleLock = new object();
    private readonly HashSet<string> selectedPaths = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
    private readonly Semaphore connections = new Semaphore(12, 12);
    private readonly JavaScriptSerializer json = new JavaScriptSerializer { MaxJsonLength = 32 * 1024 * 1024 };
    private readonly byte[] newline = { 13, 10, 13, 10 };
    private static readonly HashSet<string> Operations = new HashSet<string> {
        "campaigns", "sync", "demo", "terraforming", "calculateTerraforming"
    };
    private Process worker;
    private int sequence;
    private volatile bool stopping;
    private DateTime? closedAt;
    public string Origin { get; private set; }
    public string Address { get { return Origin + "/" + secret + "/"; } }

    public LocalPlanner(string packageRoot) {
        root = Path.GetFullPath(packageRoot);
        byte[] bytes = new byte[32];
        using (RandomNumberGenerator rng = RandomNumberGenerator.Create()) { rng.GetBytes(bytes); }
        secret = BitConverter.ToString(bytes).Replace("-", "").ToLowerInvariant();
    }
    public void Start() {
        listener.Start(12);
        int port = ((IPEndPoint)listener.LocalEndpoint).Port;
        Origin = "http://127.0.0.1:" + port.ToString(CultureInfo.InvariantCulture);
        new Thread(Serve) { IsBackground = true }.Start();
    }
    public bool WindowClosed {
        get { lock (lifecycleLock) { return closedAt.HasValue && DateTime.UtcNow.Subtract(closedAt.Value).TotalSeconds > 3; } }
    }
    private void Serve() {
        while (!stopping) {
            TcpClient client;
            try { client = listener.AcceptTcpClient(); } catch (SocketException) { break; } catch (ObjectDisposedException) { break; }
            if (!connections.WaitOne(0)) { client.Close(); continue; }
            ThreadPool.QueueUserWorkItem(delegate {
                using (client) {
                    try { Handle(client); } catch (IOException) { } catch (SocketException) { }
                    catch (Exception) { try { Respond(client.GetStream(), 400, "text/plain", "Invalid request."); } catch { } }
                    finally { connections.Release(); }
                }
            });
        }
    }
    private void Handle(TcpClient client) {
        client.ReceiveTimeout = 6000; client.SendTimeout = 7000;
        NetworkStream stream = client.GetStream();
        List<byte> bytes = new List<byte>(2048);
        int matched = 0;
        while (matched < 4 && bytes.Count < 12288) {
            int value = stream.ReadByte(); if (value < 0) return;
            bytes.Add((byte)value);
            matched = value == newline[matched] ? matched + 1 : (value == 13 ? 1 : 0);
        }
        if (matched < 4) { Respond(stream, 400, "text/plain", "Bad header."); return; }
        string[] headers = Encoding.ASCII.GetString(bytes.ToArray()).Split(new[] {"\r\n"}, StringSplitOptions.None);
        string[] line = headers[0].Split(' ');
        var fields = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        foreach (string header in headers.Skip(1)) {
            int colon = header.IndexOf(':');
            if (colon < 1) continue;
            string name = header.Substring(0, colon);
            if (fields.ContainsKey(name)) { Respond(stream, 400, "text/plain", "Duplicate header."); return; }
            fields.Add(name, header.Substring(colon + 1).Trim());
        }
        string host;
        string prefix = "/" + secret + "/";
        if (line.Length != 3 || !fields.TryGetValue("Host", out host) || "http://" + host != Origin ||
            !line[1].StartsWith(prefix, StringComparison.Ordinal)) {
            Respond(stream, 403, "text/plain", "Forbidden."); return;
        }
        string resource = line[1].Substring(prefix.Length);
        string requestOrigin;
        if (fields.TryGetValue("Origin", out requestOrigin) && requestOrigin != Origin) {
            Respond(stream, 403, "text/plain", "Forbidden."); return;
        }
        if (line[0] == "GET") {
            if (resource.Length == 0) resource = "index.html";
            if (resource == GuideFile) {
                string guide = Path.Combine(root, GuideFile);
                if (File.Exists(guide)) Respond(stream, 200, "application/pdf", File.ReadAllBytes(guide));
                else Respond(stream, 404, "text/plain", "Extract the PDF user guide from the planner ZIP alongside AuroraTerraforming.exe.");
                return;
            }
            if (!Regex.IsMatch(resource, @"^(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.(html|js|css|png|ico|svg|webp|woff2)$")) {
                Respond(stream, 404, "text/plain", "Not found."); return;
            }
            lock (lifecycleLock) { closedAt = null; }
            if (resource == "bridge.js") { Respond(stream, 200, "text/javascript; charset=utf-8", Bridge); return; }
            string file = Path.Combine(root, "ui", resource.Replace('/', Path.DirectorySeparatorChar));
            if (!File.Exists(file)) { Respond(stream, 404, "text/plain", "Not found."); return; }
            string ext = Path.GetExtension(file);
            if (resource == "index.html") {
                string html = File.ReadAllText(file).Replace("connect-src 'none'", "connect-src 'self'")
                    .Replace("<script type=\"module\" src=\"./app.js\"></script>", "<script src=\"./bridge.js\"></script><script type=\"module\" src=\"./app.js\"></script>");
                Respond(stream, 200, "text/html; charset=utf-8", html); return;
            }
            var types = new Dictionary<string,string> {{".css","text/css; charset=utf-8"},{".js","text/javascript; charset=utf-8"},
                {".png","image/png"},{".ico","image/x-icon"},{".svg","image/svg+xml"},{".webp","image/webp"},{".woff2","font/woff2"}};
            string mime;
            if (!types.TryGetValue(ext, out mime)) { Respond(stream, 404, "text/plain", "Not found."); return; }
            Respond(stream, 200, mime, File.ReadAllBytes(file)); return;
        }
        if (line[0] != "POST" || requestOrigin != Origin) { Respond(stream, 403, "text/plain", "Forbidden."); return; }
        if (resource == "closed") {
            lock (lifecycleLock) { closedAt = DateTime.UtcNow; }
            Respond(stream, 200, "text/plain", ""); return;
        }
        string confirmed, lengthHeader, media; int length;
        if (resource != "rpc" || !fields.TryGetValue("X-Planner-Token", out confirmed) || confirmed != secret ||
            !fields.TryGetValue("Content-Type", out media) || media != "application/json" || fields.ContainsKey("Transfer-Encoding") ||
            !fields.TryGetValue("Content-Length", out lengthHeader) || !int.TryParse(lengthHeader, out length) || length < 2 || length > 65536) {
            Respond(stream, 403, "text/plain", "Forbidden."); return;
        }
        byte[] body = new byte[length];
        for (int i = 0; i < length;) { int got = stream.Read(body, i, length - i); if (got == 0) return; i += got; }
        try {
            string result;
            lock (workerLock) {
                var request = json.Deserialize<Dictionary<string,object>>(Encoding.UTF8.GetString(body));
                object opValue, argsValue;
                if (request == null || !request.TryGetValue("op", out opValue) || !(opValue is string)) throw new ArgumentException("Unknown operation.");
                string op = (string)opValue;
                var args = request.TryGetValue("args", out argsValue) ? argsValue as Dictionary<string,object> : null;
                if (op == "pickSave") {
                    string picked = PickSave();
                    if (picked != null) selectedPaths.Add(picked);
                    result = json.Serialize(new { ok = true, result = picked });
                } else {
                    if (!Operations.Contains(op) || args == null) throw new ArgumentException("Unknown operation.");
                    if (op == "campaigns" || op == "sync") {
                        object supplied;
                        if (!args.TryGetValue("path", out supplied) || !(supplied is string) || !selectedPaths.Contains((string)supplied))
                            throw new ArgumentException("Select the save with the file picker first.");
                    }
                    result = RunWorker(op, args);
                }
            }
            Respond(stream, 200, "application/json", result);
        } catch (Exception error) {
            string result;
            lock (workerLock) { result = json.Serialize(new { ok = false, error = new { message = error.Message } }); }
            Respond(stream, 200, "application/json", result);
        }
    }
    private string RunWorker(string op, object args) {
        if (worker == null || worker.HasExited) {
            if (worker != null) worker.Dispose();
            string python = Path.Combine(root, "runtime", "python.exe");
            string runner = Path.Combine(root, "backend", "runner.py");
            var start = new ProcessStartInfo(python, "-I -B -u \"" + runner + "\"") {
                UseShellExecute = false, CreateNoWindow = true, WorkingDirectory = root,
                RedirectStandardInput = true, RedirectStandardOutput = true, RedirectStandardError = true,
                StandardOutputEncoding = new UTF8Encoding(false), StandardErrorEncoding = new UTF8Encoding(false)
            };
            worker = Process.Start(start);
            worker.ErrorDataReceived += delegate {};
            worker.BeginErrorReadLine();
        }
        string request = json.Serialize(new { id = ++sequence, op = op, args = args });
        // Raw UTF-8 avoids the Windows console code page corrupting Unicode save paths.
        byte[] payload = new UTF8Encoding(false).GetBytes(request + "\n");
        worker.StandardInput.BaseStream.Write(payload, 0, payload.Length);
        worker.StandardInput.BaseStream.Flush();
        string line = worker.StandardOutput.ReadLine();
        if (String.IsNullOrEmpty(line)) throw new IOException("The local planner stopped. Load the campaign again.");
        return line;
    }
    private static string PickSave() {
        string path = null; Exception failure = null;
        Thread dialog = new Thread(delegate() {
            try {
                using (Form owner = new Form { TopMost = true, ShowInTaskbar = false, Opacity = 0, Width = 1, Height = 1 })
                using (OpenFileDialog picker = new OpenFileDialog { Title = "Open Aurora save", Filter = "Aurora database (*.db)|*.db|All files (*.*)|*.*",
                    FileName = "AuroraDB.db", RestoreDirectory = true, CheckFileExists = true }) {
                    owner.Show(); owner.Activate();
                    if (picker.ShowDialog(owner) == DialogResult.OK) path = Path.GetFullPath(picker.FileName);
                }
            } catch (Exception error) { failure = error; }
        });
        dialog.SetApartmentState(ApartmentState.STA); dialog.IsBackground = true; dialog.Start(); dialog.Join();
        if (failure != null) throw failure;
        return path;
    }
    private static void Respond(Stream stream, int status, string mime, string value) {
        Respond(stream, status, mime, Encoding.UTF8.GetBytes(value));
    }
    private static void Respond(Stream stream, int status, string mime, byte[] bytes) {
        string code = status == 200 ? "OK" : (status == 404 ? "Not Found" : (status == 403 ? "Forbidden" : "Bad Request"));
        string headers = "HTTP/1.1 " + status + " " + code + "\r\nContent-Type: " + mime + "\r\nContent-Length: " + bytes.Length.ToString(CultureInfo.InvariantCulture) +
            "\r\nCache-Control: no-store\r\nConnection: close\r\nReferrer-Policy: no-referrer\r\nX-Content-Type-Options: nosniff\r\nX-Frame-Options: DENY" +
            "\r\nContent-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; " +
            "font-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; frame-src 'none'; base-uri 'none'; form-action 'none'\r\n\r\n";
        byte[] head = Encoding.ASCII.GetBytes(headers);
        stream.Write(head,0,head.Length); stream.Write(bytes,0,bytes.Length);
    }
    private const string Bridge = @"'use strict';
(() => {
  const token = location.pathname.split('/')[1];
  async function call(op, args) {
    const response = await fetch('./rpc', { method: 'POST', cache: 'no-store', credentials: 'omit',
      headers: {'Content-Type':'application/json','X-Planner-Token':token}, body: JSON.stringify({op,args}) });
    if (!response.ok) throw new Error('The local planner could not be reached. Reopen the app and try again.');
    const reply = await response.json();
    if (!reply.ok) throw new Error(reply.error?.message || 'The local operation failed.');
    return reply.result;
  }
  Object.defineProperty(window, 'planner', { value: Object.freeze({request:call, pickSave:()=>call('pickSave',{})}) });
  addEventListener('pagehide', event => { if (!event.persisted) navigator.sendBeacon('./closed','1'); });
})();";
    public void Dispose() {
        stopping = true; listener.Stop();
        // A forecast or native picker may still be running on a background thread.
        Process running = worker;
        if (running != null) {
            try { if (!running.HasExited) running.Kill(); } catch { }
            running.Dispose();
        }
    }
}

internal static class Launcher {
    [STAThread]
    public static int Main() {
        string profile = null;
        try {
            string root = AppDomain.CurrentDomain.BaseDirectory;
            string browser = FindBrowser();
            if (browser == null) throw new InvalidOperationException("Install Microsoft Edge or Google Chrome to open the planner window.");
            if (!File.Exists(Path.Combine(root,"ui","index.html")) || !File.Exists(Path.Combine(root,"runtime","python.exe")))
                throw new FileNotFoundException("Extract the whole planner ZIP into one folder before starting it.");
            string temp = Path.GetTempPath();
            profile = Path.Combine(temp, "AuroraTerraforming-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(profile);
            using (var planner = new LocalPlanner(root)) {
                planner.Start();
                string options = "--app=\"" + planner.Address + "\" --user-data-dir=\"" + profile + "\" --window-size=1330,900 " +
                    "--disable-background-mode --disable-background-networking --disable-component-update --disable-sync --disable-domain-reliability " +
                    "--disable-extensions --disable-default-apps --disable-breakpad --disable-crash-reporter --no-first-run --no-default-browser-check " +
                    "--no-proxy-server";
                using (Process window = Process.Start(new ProcessStartInfo(browser, options) { UseShellExecute = false, WorkingDirectory = root })) {
                    while (!window.WaitForExit(350) && !planner.WindowClosed) { }
                    if (planner.WindowClosed && !window.HasExited) {
                        window.CloseMainWindow(); window.WaitForExit(1800);
                    }
                }
            }
            return 0;
        } catch (Exception error) {
            MessageBox.Show(error.Message, "Aurora Terraforming Planner", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        } finally {
            if (profile != null && Path.GetDirectoryName(Path.GetFullPath(profile)).Equals(Path.GetFullPath(Path.GetTempPath()).TrimEnd('\\'),StringComparison.OrdinalIgnoreCase)
                && Regex.IsMatch(Path.GetFileName(profile), @"^AuroraTerraforming-[a-f0-9]{32}$")) {
                try { Directory.Delete(profile, true); } catch (IOException) { } catch (UnauthorizedAccessException) { }
            }
        }
    }
    private static string FindBrowser() {
        string[] bases = {Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData)};
        foreach (string relative in new[] {@"Microsoft\Edge\Application\msedge.exe",@"Google\Chrome\Application\chrome.exe"}) {
            foreach (string folder in bases) {
                string candidate = Path.Combine(folder, relative);
                if (File.Exists(candidate)) return candidate;
            }
        }
        return null;
    }
}
