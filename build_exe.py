"""
build_exe.py
سكربت بناء الملف التنفيذي المستقل (FlowChart_School.exe)
يقوم بدمج جميع ملفات التطبيق (HTML, CSS, JS) داخل ملف تنفيذي واحد مستقل (.exe)
يعمل مباشرة على أي حاسوب مدرسي بنظام Windows دون الحاجة لتثبيت Python أو اتصال بالإنترنت.
"""

import base64
import io
import os
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
APP_DIR = ROOT_DIR / "app"
OUTPUT_EXE = ROOT_DIR / "FlowChart_School.exe"


def create_app_zip_base64() -> str:
    """ضغط مجلد الواجهة app بالكامل وتحويله إلى نص Base64 لتضمينه داخل ملف الـ .exe"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for file_path in APP_DIR.rglob("*"):
            if file_path.is_file():
                rel_path = file_path.relative_to(APP_DIR).as_posix()
                zf.write(file_path, rel_path)
    return base64.b64encode(buf.getvalue()).decode("ascii")


CSHARP_TEMPLATE = r"""
using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using System.Windows.Forms;

namespace FlowChartSchool
{
    static class Program
    {
        private const string EMBEDDED_ZIP_B64 = "__EMBEDDED_ZIP_B64__";

        [STAThread]
        static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            try
            {
                string exeDir = AppDomain.CurrentDomain.BaseDirectory;
                string dataDir = GetWritableDataDir(exeDir);
                string runtimeAppDir = Path.Combine( exeDir, "app" );

                // إذا لم يكن مجلد app موجوداً بجانب الـ exe، نقوم باستخراجه تلقائياً من داخل الـ exe نفسه!
                if (!Directory.Exists(runtimeAppDir) || !File.Exists(Path.Combine(runtimeAppDir, "index.html")))
                {
                    runtimeAppDir = Path.Combine(dataDir, "app_bundle_v1");
                    ExtractEmbeddedApp(runtimeAppDir);
                }

                string configPath = Path.Combine(dataDir, "school_config.json");
                int port = FindAvailablePort(18420);

                HttpListener listener = new HttpListener();
                string prefix = string.Format("http://127.0.0.1:{0}/", port);
                listener.Prefixes.Add(prefix);
                listener.Start();

                Thread serverThread = new Thread(() => ServeRequests(listener, runtimeAppDir, configPath));
                serverThread.IsBackground = true;
                serverThread.Start();

                string url = prefix + "index.html";
                string browserExe = FindDesktopBrowser();

                if (browserExe != null)
                {
                    string profileDir = Path.Combine(dataDir, "window_profile");
                    Directory.CreateDirectory(profileDir);

                    ProcessStartInfo psi = new ProcessStartInfo
                    {
                        FileName = browserExe,
                        Arguments = string.Format("--app=\"{0}\" --user-data-dir=\"{1}\" --window-size=1340,840 --disable-extensions --no-first-run --no-default-browser-check", url, profileDir),
                        UseShellExecute = false
                    };
                    Process proc = Process.Start(psi);
                    if (proc != null)
                    {
                        proc.WaitForExit();
                        listener.Stop();
                        return;
                    }
                }

                // البديل في حال عدم وجود Edge/Chrome: فتح المتصفح الافتراضي
                Process.Start(new ProcessStartInfo(url) { UseShellExecute = true });
                Thread.Sleep(60000 * 60); // إبقاء الخادم المحلي نشطاً طوال الحصة
            }
            catch (Exception ex)
            {
                MessageBox.Show("حدث خطأ أثناء تشغيل البرنامج:\n" + ex.Message, "مُخطِّط", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        static string GetWritableDataDir(string exeDir)
        {
            try
            {
                string testFile = Path.Combine(exeDir, ".write_test");
                File.WriteAllText(testFile, "ok");
                File.Delete(testFile);
                return exeDir;
            }
            catch
            {
                string appData = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "FlowChart_School");
                Directory.CreateDirectory(appData);
                return appData;
            }
        }

        static void ExtractEmbeddedApp(string targetDir)
        {
            byte[] zipBytes = Convert.FromBase64String(EMBEDDED_ZIP_B64);
            string tempZip = Path.Combine(Path.GetTempPath(), "flowchart_app_" + Guid.NewGuid().ToString("N") + ".zip");
            File.WriteAllBytes(tempZip, zipBytes);
            try
            {
                if (Directory.Exists(targetDir))
                {
                    Directory.Delete(targetDir, true);
                }
                ZipFile.ExtractToDirectory(tempZip, targetDir);
            }
            finally
            {
                if (File.Exists(tempZip)) File.Delete(tempZip);
            }
        }

        static int FindAvailablePort(int preferred)
        {
            try
            {
                TcpListener l = new TcpListener(IPAddress.Loopback, preferred);
                l.Start();
                l.Stop();
                return preferred;
            }
            catch
            {
                TcpListener l = new TcpListener(IPAddress.Loopback, 0);
                l.Start();
                int port = ((IPEndPoint)l.LocalEndpoint).Port;
                l.Stop();
                return port;
            }
        }

        static string FindDesktopBrowser()
        {
            string[] candidates = new string[]
            {
                @"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                @"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"Microsoft\Edge\Application\msedge.exe"),
                @"C:\Program Files\Google\Chrome\Application\chrome.exe",
                @"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"Google\Chrome\Application\chrome.exe")
            };
            foreach (string c in candidates)
            {
                if (File.Exists(c)) return c;
            }
            return null;
        }

        static void ServeRequests(HttpListener listener, string appDir, string configPath)
        {
            while (listener.IsListening)
            {
                try
                {
                    HttpListenerContext ctx = listener.GetContext();
                    HttpListenerRequest req = ctx.Request;
                    HttpListenerResponse res = ctx.Response;

                    string urlPath = req.Url.AbsolutePath;

                    if (urlPath == "/api/config")
                    {
                        if (req.HttpMethod == "GET")
                        {
                            res.ContentType = "application/json; charset=utf-8";
                            string json = File.Exists(configPath) ? File.ReadAllText(configPath, Encoding.UTF8) : "{}";
                            byte[] buf = Encoding.UTF8.GetBytes(json);
                            res.ContentLength64 = buf.Length;
                            res.OutputStream.Write(buf, 0, buf.Length);
                            res.OutputStream.Close();
                            continue;
                        }
                        else if (req.HttpMethod == "POST")
                        {
                            using (StreamReader sr = new StreamReader(req.InputStream, Encoding.UTF8))
                            {
                                string body = sr.ReadToEnd();
                                File.WriteAllText(configPath, body, Encoding.UTF8);
                            }
                            res.ContentType = "application/json; charset=utf-8";
                            byte[] okBuf = Encoding.UTF8.GetBytes("{\"ok\":true}");
                            res.ContentLength64 = okBuf.Length;
                            res.OutputStream.Write(okBuf, 0, okBuf.Length);
                            res.OutputStream.Close();
                            continue;
                        }
                    }

                    if (urlPath == "/" || urlPath == "") urlPath = "/index.html";
                    string relPath = urlPath.TrimStart('/').Replace('/', Path.DirectorySeparatorChar);
                    string fullPath = Path.Combine(appDir, relPath);

                    if (File.Exists(fullPath))
                    {
                        res.ContentType = GetMimeType(fullPath);
                        byte[] fileBytes = File.ReadAllBytes(fullPath);
                        res.ContentLength64 = fileBytes.Length;
                        res.OutputStream.Write(fileBytes, 0, fileBytes.Length);
                    }
                    else
                    {
                        res.StatusCode = 404;
                    }
                    res.OutputStream.Close();
                }
                catch
                {
                    // تجاهل الأخطاء عند إغلاق البرنامج
                }
            }
        }

        static string GetMimeType(string filePath)
        {
            string ext = Path.GetExtension(filePath).ToLowerInvariant();
            if (ext == ".html") return "text/html; charset=utf-8";
            if (ext == ".css") return "text/css; charset=utf-8";
            if (ext == ".js") return "application/javascript; charset=utf-8";
            if (ext == ".json") return "application/json; charset=utf-8";
            if (ext == ".svg") return "image/svg+xml";
            if (ext == ".png") return "image/png";
            return "application/octet-stream";
        }
    }
}
"""


def build():
    csc_paths = [
        r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe",
        r"C:\Windows\Microsoft.NET\Framework\v4.0.30319\csc.exe",
    ]
    csc_exe = next((p for p in csc_paths if os.path.isfile(p)), None)
    if not csc_exe:
        print("Error: Could not find Microsoft .NET csc.exe compiler.")
        sys.exit(1)

    print("1. Packing app/ directory into standalone embedded archive...")
    b64_zip = create_app_zip_base64()

    cs_code = CSHARP_TEMPLATE.replace("__EMBEDDED_ZIP_B64__", b64_zip)
    cs_file = ROOT_DIR / "_launcher_build.cs"
    cs_file.write_text(cs_code, encoding="utf-8")

    try:
        print("2. Compiling standalone Windows executable (FlowChart_School.exe)...")
        cmd = [
            csc_exe,
            "/target:winexe",
            "/optimize+",
            f"/out:{OUTPUT_EXE}",
            "/r:System.dll",
            "/r:System.Net.dll",
            "/r:System.Windows.Forms.dll",
            "/r:System.IO.Compression.FileSystem.dll",
            str(cs_file),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print("Compilation failed:")
            print(result.stdout)
            print(result.stderr)
            sys.exit(1)
        print(f"Success! Built standalone executable: {OUTPUT_EXE}")
    finally:
        if cs_file.exists():
            cs_file.unlink()


if __name__ == "__main__":
    build()
