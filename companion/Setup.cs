// Per-user, offline distribution for a fixed Windows x64 test build.
// The externally supplied installer digest remains the operator's trust anchor.
using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Security.Cryptography;
using System.Windows.Forms;

internal static class Setup {
    const string Title = "SENTRY · Windows x64 · Prueba local";
    const string Release = "0.3.0";

    static string Extract(string root) {
        var assembly = Assembly.GetExecutingAssembly();
        using (var payload = assembly.GetManifestResourceStream("package.zip"))
        using (var expected = new StreamReader(assembly.GetManifestResourceStream("sha256.txt")))
        using (var sha = SHA256.Create()) {
            var hash = BitConverter.ToString(sha.ComputeHash(payload)).Replace("-", "");
            if (hash != expected.ReadToEnd().Trim()) throw new InvalidDataException("Paquete dañado.");
            var target = Path.Combine(root, Release + "-" + hash.Substring(0, 12));
            if (Directory.Exists(target)) throw new IOException("Esta versión ya existe. Abre el cliente desde su carpeta.");
            var stage = Path.Combine(root, "staging-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(stage);
            payload.Position = 0;
            using (var zip = new ZipArchive(payload, ZipArchiveMode.Read)) {
                zip.ExtractToDirectory(stage);
            }
            var client = Path.Combine("companion", "SentryDesktop.exe");
            if (!File.Exists(Path.Combine(stage, client))) throw new InvalidDataException("Falta el cliente.");
            Directory.Move(stage, target);
            return Path.Combine(target, client);
        }
    }

    [STAThread]
    static int Main(string[] args) {
        bool test = args.Length == 1 && args[0] == "--verify";
        try {
            if (!Environment.Is64BitOperatingSystem) throw new PlatformNotSupportedException();
            if (test) {
                Extract(Path.Combine(Environment.CurrentDirectory, "verify-package"));
                return 0;
            }
            var root = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                                    "SentryLocal");
            if (MessageBox.Show("Instalar la versión de prueba " + Release + " en\n" + root +
                "\n\nSe conservarán las versiones anteriores. Requiere WebView2.",
                Title, MessageBoxButtons.OKCancel) != DialogResult.OK) return 0;
            var client = Extract(root);
            if (MessageBox.Show("Cliente instalado en\n" + client + "\n\n¿Abrir SENTRY?",
                Title, MessageBoxButtons.YesNo) == DialogResult.Yes)
                Process.Start(new ProcessStartInfo(client) {UseShellExecute=false});
            return 0;
        } catch (Exception error) {
            if (!test) MessageBox.Show(error.Message, Title, MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
