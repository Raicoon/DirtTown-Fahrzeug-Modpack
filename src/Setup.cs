using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;

[assembly: AssemblyTitle("Dirt Town Komplettpaket")]
[assembly: AssemblyVersion("1.3.0.0")]

namespace CompleteModpack
{
    public sealed class PayloadFile
    {
        public string Name { get; set; }
        public string Sha256 { get; set; }
        public long Size { get; set; }
    }
    public sealed class Manifest
    {
        public string Id { get; set; }
        public string Version { get; set; }
        public string GameBuild { get; set; }
        public string SuggestedGameDirectory { get; set; }
        public string ExeSha256 { get; set; }
        public string OriginalPackSha256 { get; set; }
        public string ModdedPackSha256 { get; set; }
        public long OriginalPackSize { get; set; }
        public string OriginalHeaderBase64 { get; set; }
        public string[] AcceptedPackSha256 { get; set; }
        public string PreviousPackSha256 { get; set; }
        public string LegacyPackSha256 { get; set; }
        public double BodyScale { get; set; }
        public double PowerKw { get; set; }
        public double BucketVolumeScale { get; set; }
        public double BodyDropM { get; set; }
        public PayloadFile[] Files { get; set; }
    }
    internal sealed class Entry
    {
        public string Name;
        public byte Compression;
        public long Offset, RawSize, StoredSize;
    }
    internal static class Core
    {
        public static readonly Manifest Spec = LoadManifest();
        private static readonly byte[] Key = FromHex("df022f76cac10a0a53bec444b6d5165d27bff9685ee55d3fecd6f75a13d27a8a");
        private static readonly string[] Allowed = { "machines/dozer.coarse", "machines/dozer.mesh", "machines/dozer.toml", "machines/dozer.walk.toml", "machines/dozer_rig.toml", "machines/excavator.coarse", "machines/excavator.excavator_bucket.walk.toml", "machines/excavator.mesh", "machines/excavator.toml", "machines/excavator.walk.toml", "machines/hauler.coarse", "machines/hauler.mesh", "machines/hauler_rig.toml", "machines/hauler.toml", "machines/hauler.walk.toml", "machines/large_loader.bucket.walk.toml", "machines/large_loader.coarse", "machines/large_loader.mesh", "machines/large_loader.toml", "machines/large_loader.walk.toml", "machines/loader_planing_bucket.coarse", "machines/loader_planing_bucket.mesh", "machines/loader_planing_bucket.toml", "machines/loader_rock_bucket.coarse", "machines/loader_rock_bucket.mesh", "machines/loader_rock_bucket.toml", "machines/planing_bucket.coarse", "machines/planing_bucket.mesh", "machines/planing_bucket.toml", "machines/rock_bucket.coarse", "machines/rock_bucket.mesh", "machines/rock_bucket.toml", "machines/rock_claw.coarse", "machines/rock_claw.mesh", "machines/rock_claw.toml", "rock.toml" };

        private static Manifest LoadManifest()
        {
            using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("ModManifest.json"))
            using (var reader = new StreamReader(stream, Encoding.UTF8))
            {
                Manifest result = new JavaScriptSerializer().Deserialize<Manifest>(reader.ReadToEnd());
                if (result.Id != "tk-complete-modpack" || result.Files == null || result.Files.Length != 36 || result.AcceptedPackSha256 == null || result.OriginalPackSize < 24 || Convert.FromBase64String(result.OriginalHeaderBase64).Length != 24)
                    throw new InvalidDataException("Die eingebauten Mod-Daten sind unvollstaendig.");
                return result;
            }
        }
        private static byte[] FromHex(string text)
        {
            return Enumerable.Range(0, text.Length / 2).Select(i => Convert.ToByte(text.Substring(i * 2, 2), 16)).ToArray();
        }
        public static string Hash(string path)
        {
            using (var file = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
            using (var sha = SHA256.Create())
                return BitConverter.ToString(sha.ComputeHash(file)).Replace("-", "").ToLowerInvariant();
        }
        private static string Hash(byte[] bytes)
        {
            using (var sha = SHA256.Create())
                return BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant();
        }
        private static byte[] Crypt(byte[] bytes, long offset)
        {
            var result = new byte[bytes.Length];
            for (int i = 0; i < bytes.Length; i++) result[i] = (byte)(bytes[i] ^ Key[(int)((offset + i - 4) & 31)]);
            return result;
        }
        public static void EnsureGameClosed()
        {
            foreach (Process process in Process.GetProcessesByName("dirttown"))
            {
                using (process)
                    if (!process.HasExited) throw new InvalidOperationException("Dirt Town laeuft noch. Bitte zuerst im Spiel speichern und das Spiel vollstaendig beenden.");
            }
        }
        public static string BackupDirectory(string game)
        {
            return Path.Combine(Path.GetFullPath(game), "TK-Komplettpaket-Backup-27290801");
        }
        public static string OriginalBackup(string game)
        {
            return Path.Combine(BackupDirectory(game), "data.original.pack");
        }
        public static bool IsAccepted(string hash)
        { return Spec.AcceptedPackSha256.Contains(hash, StringComparer.OrdinalIgnoreCase); }
        public static string FindGameDirectory()
        {
            var roots = new List<string>();
            try
            {
                using (var key = Microsoft.Win32.Registry.CurrentUser.OpenSubKey(@"Software\Valve\Steam"))
                    if (key != null) roots.Add(Convert.ToString(key.GetValue("SteamPath")));
                using (var key = Microsoft.Win32.Registry.LocalMachine.OpenSubKey(@"SOFTWARE\WOW6432Node\Valve\Steam"))
                    if (key != null) roots.Add(Convert.ToString(key.GetValue("InstallPath")));
            }
            catch { }
            roots.Add(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), "Steam"));
            return FindGameDirectory(roots, Spec.SuggestedGameDirectory);
        }
        public static string FindGameDirectory(IEnumerable<string> steamRoots, string fallback)
        {
            var libraries = new List<string>();
            foreach (string root in steamRoots.Where(s => !String.IsNullOrWhiteSpace(s)).Distinct(StringComparer.OrdinalIgnoreCase))
            {
                libraries.Add(root);
                string file = Path.Combine(root, "steamapps", "libraryfolders.vdf");
                if (!File.Exists(file)) continue;
                try
                {
                    foreach (System.Text.RegularExpressions.Match match in System.Text.RegularExpressions.Regex.Matches(
                        File.ReadAllText(file), "\"(?:path|[0-9]+)\"\\s*\"((?:\\\\.|[^\"\\\\])*)\""))
                        libraries.Add(match.Groups[1].Value.Replace(@"\\", @"\"));
                }
                catch { }
            }
            foreach (string library in libraries.Distinct(StringComparer.OrdinalIgnoreCase))
            {
                try
                {
                    string game = Path.Combine(library, "steamapps", "common", "Dirt Town");
                    if (File.Exists(Path.Combine(game,"dirttown.exe")) && File.Exists(Path.Combine(game,"data.pack"))) return game;
                }
                catch { }
            }
            return fallback;
        }
        public static void CheckGame(string game)
        {
            string exe = Path.Combine(game, "dirttown.exe");
            string pack = Path.Combine(game, "data.pack");
            if (!File.Exists(exe) || !File.Exists(pack)) throw new IOException("Bitte den Dirt-Town-Spielordner mit dirttown.exe und data.pack auswaehlen.");
            if (Hash(exe) != Spec.ExeSha256) throw new InvalidDataException("Diese Spielversion passt nicht zum getesteten Umbau (Steam-Build " + Spec.GameBuild + "). Es wird nichts installiert.");
            string manifest = Path.GetFullPath(Path.Combine(game,"..","..","appmanifest_5275590.acf"));
            if (File.Exists(manifest))
            {
                var match = System.Text.RegularExpressions.Regex.Match(File.ReadAllText(manifest), "\"StateFlags\"\\s*\"([0-9]+)\"");
                if (!match.Success || match.Groups[1].Value != "4") throw new IOException("Steam hat noch eine Pruefung oder ein Update offen. Bitte zuerst in Steam vollstaendig abschliessen lassen.");
            }
        }
        private static List<Entry> ReadEntries(string file)
        {
            using (var stream = new FileStream(file, FileMode.Open, FileAccess.Read, FileShare.Read))
            using (var reader = new BinaryReader(stream, Encoding.UTF8))
            {
                if (Encoding.ASCII.GetString(reader.ReadBytes(4)) != "DIGP") throw new InvalidDataException("Unbekanntes Archivformat.");
                byte[] header = Crypt(reader.ReadBytes(20), 4);
                uint version = BitConverter.ToUInt32(header, 0);
                long offset = BitConverter.ToInt64(header, 4), size = BitConverter.ToInt64(header, 12);
                if (version != 1 || offset < 24 || size < 4 || size > 4 * 1024 * 1024 || offset + size != stream.Length)
                    throw new InvalidDataException("Das Spielarchiv ist ungueltig oder unvollstaendig.");
                stream.Position = offset;
                byte[] index = Crypt(reader.ReadBytes((int)size), offset);
                using (var indexStream = new MemoryStream(index))
                using (var rows = new BinaryReader(indexStream, Encoding.UTF8))
                {
                    uint count = rows.ReadUInt32();
                    if (count > 100000) throw new InvalidDataException("Unbekannter Archivindex.");
                    var entries = new List<Entry>();
                    var names = new HashSet<string>(StringComparer.Ordinal);
                    for (int i = 0; i < count; i++)
                    {
                        ushort length = rows.ReadUInt16();
                        byte[] name = rows.ReadBytes(length);
                        if (name.Length != length) throw new EndOfStreamException();
                        var entry = new Entry { Name = new UTF8Encoding(false, true).GetString(name), Compression = rows.ReadByte(),
                            Offset = rows.ReadInt64(), RawSize = rows.ReadInt64(), StoredSize = rows.ReadInt64() };
                        if (!names.Add(entry.Name) || entry.Compression > 1 || entry.Offset < 24 || entry.RawSize < 0 || entry.StoredSize < 0 || entry.Offset + entry.StoredSize > offset)
                            throw new InvalidDataException("Ungueltiger Archiveintrag.");
                        entries.Add(entry);
                    }
                    if (indexStream.Position != indexStream.Length) throw new InvalidDataException("Unerwarteter Archivinhalt.");
                    return entries;
                }
            }
        }
        private static Dictionary<string, byte[]> ReadPayload()
        {
            var files = new Dictionary<string, byte[]>(StringComparer.Ordinal);
            using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("Payload.zip"))
            using (var zip = new ZipArchive(stream, ZipArchiveMode.Read))
            {
                if (zip.Entries.Count != Allowed.Length) throw new InvalidDataException("Unerwartete Mod-Dateien.");
                foreach (var spec in Spec.Files)
                {
                    if (!Allowed.Contains(spec.Name, StringComparer.Ordinal) || files.ContainsKey(spec.Name)) throw new InvalidDataException("Unerwarteter Mod-Pfad.");
                    var entry = zip.GetEntry(spec.Name);
                    if (entry == null || entry.Length != spec.Size || spec.Size > 24 * 1024 * 1024) throw new InvalidDataException("Die Mod-Datei ist unvollstaendig.");
                    using (var source = entry.Open())
                    using (var buffer = new MemoryStream())
                    {
                        source.CopyTo(buffer);
                        byte[] bytes = buffer.ToArray();
                        if (Hash(bytes) != spec.Sha256) throw new InvalidDataException("Pruefsumme der Mod-Datei stimmt nicht: " + spec.Name);
                        files.Add(spec.Name, bytes);
                    }
                }
            }
            return files;
        }
        public static void BuildArchive(string source, string destination)
        {
            if (Hash(source) != Spec.OriginalPackSha256) throw new InvalidDataException("Das Spielarchiv wurde aktualisiert oder bereits durch einen anderen Mod geaendert. Dieser Umbau wird nicht darueber installiert.");
            List<Entry> entries = ReadEntries(source);
            var payload = ReadPayload();
            if (payload.Keys.Any(name => !entries.Any(e => e.Name == name))) throw new InvalidDataException("Eine benoetigte Fahrzeugdatei fehlt.");
            File.Copy(source, destination, false);
            using (var file = new FileStream(destination, FileMode.Open, FileAccess.ReadWrite, FileShare.None))
            using (var writer = new BinaryWriter(file, Encoding.UTF8))
            {
                file.Position = file.Length;
                foreach (var item in Spec.Files)
                {
                    while ((file.Position & 31) != 0) writer.Write((byte)0);
                    long offset = file.Position;
                    byte[] content = payload[item.Name];
                    writer.Write(Crypt(content, offset));
                    Entry entry = entries.First(e => e.Name == item.Name);
                    entry.Compression = 0; entry.Offset = offset; entry.RawSize = content.Length; entry.StoredSize = content.Length;
                }
                while ((file.Position & 31) != 0) writer.Write((byte)0);
                long indexOffset = file.Position;
                byte[] index;
                using (var buffer = new MemoryStream())
                using (var rows = new BinaryWriter(buffer, Encoding.UTF8))
                {
                    rows.Write((uint)entries.Count);
                    foreach (Entry entry in entries)
                    {
                        byte[] name = Encoding.UTF8.GetBytes(entry.Name);
                        rows.Write((ushort)name.Length); rows.Write(name); rows.Write(entry.Compression);
                        rows.Write(entry.Offset); rows.Write(entry.RawSize); rows.Write(entry.StoredSize);
                    }
                    rows.Flush(); index = buffer.ToArray();
                }
                writer.Write(Crypt(index, indexOffset));
                byte[] header;
                using (var buffer = new MemoryStream())
                using (var fields = new BinaryWriter(buffer))
                { fields.Write((uint)1); fields.Write(indexOffset); fields.Write((long)index.Length); fields.Flush(); header = buffer.ToArray(); }
                file.Position = 4; writer.Write(Crypt(header, 4)); writer.Flush(); file.Flush(true);
            }
            ValidateModifiedArchive(destination);
        }
        private static void ValidateModifiedArchive(string path)
        {
            if (Hash(path) != Spec.ModdedPackSha256) throw new InvalidDataException("Die Pruefsumme des erzeugten Umbaus stimmt nicht. Die Installation wird gestoppt.");
            List<Entry> entries = ReadEntries(path);
            using (var file = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
            using (var reader = new BinaryReader(file))
                foreach (var spec in Spec.Files)
                {
                    Entry entry = entries.Single(e => e.Name == spec.Name);
                    if (entry.Compression != 0 || entry.RawSize != spec.Size || entry.StoredSize != spec.Size) throw new InvalidDataException("Fahrzeugdatei stimmt nicht mit dem Umbau ueberein.");
                    file.Position = entry.Offset;
                    byte[] bytes = Crypt(reader.ReadBytes((int)entry.StoredSize), entry.Offset);
                    if (Hash(bytes) != spec.Sha256) throw new InvalidDataException("Fahrzeugdatei konnte nicht korrekt zurueckgelesen werden.");
                }
        }
        private static void BackupSaves(string game)
        {
            string root = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "Dirt Town");
            if (!Directory.Exists(root)) return;
            var files = new List<string>();
            foreach (string profile in Directory.GetDirectories(root))
            {
                if (!System.Text.RegularExpressions.Regex.IsMatch(Path.GetFileName(profile), @"^[0-9]+$")) continue;
                foreach (string folder in new[] { "saves", "player" })
                {
                    string directory = Path.Combine(profile, folder);
                    if (Directory.Exists(directory)) files.AddRange(Directory.GetFiles(directory).Where(f => f.EndsWith(".save", StringComparison.OrdinalIgnoreCase) || f.EndsWith(".toml", StringComparison.OrdinalIgnoreCase)));
                }
            }
            if (files.Count == 0) return;
            string zip = Path.Combine(BackupDirectory(game), "Spielstaende-vor-Umbau-" + DateTime.Now.ToString("yyyyMMdd-HHmmss-fff", CultureInfo.InvariantCulture) + ".zip");
            using (var stream = new FileStream(zip, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            using (var archive = new ZipArchive(stream, ZipArchiveMode.Create))
                foreach (string file in files)
                    archive.CreateEntryFromFile(file, file.Substring(root.Length + 1).Replace('\\', '/'), CompressionLevel.Optimal);
        }
        public static string Install(string game, Action ensureClosed, bool includeSaveBackup)
        {
            game=Path.GetFullPath(game);ensureClosed();CheckGame(game);
            string pack=Path.Combine(game,"data.pack"),current=Hash(pack);
            if(current==Spec.ModdedPackSha256) return "Das Fahrzeugpaket 1.3.0 ist bereits installiert.";
            if(!IsAccepted(current)) throw new InvalidDataException("Unbekanntes Spielarchiv. Bitte zuerst das aktuelle Steam-Original dieses Builds herstellen. Alte Archive werden nicht uebernommen.");
            string temporary=Path.Combine(game,".tk-complete-"+Guid.NewGuid().ToString("N")+".tmp");
            string canonical=Path.Combine(game,".tk-base-"+Guid.NewGuid().ToString("N")+".tmp");
            try
            {
                ReconstructOriginal(pack,canonical);
                Directory.CreateDirectory(BackupDirectory(game));string backup=OriginalBackup(game);
                if(!File.Exists(backup)) File.Copy(canonical,backup,false);
                if(Hash(backup)!=Spec.OriginalPackSha256) throw new InvalidDataException("Die Original-Sicherung dieses Builds ist beschaedigt. Sie wird nicht ueberschrieben.");
                if(includeSaveBackup) BackupSaves(game);
                BuildArchive(canonical,temporary);ensureClosed();CheckGame(game);
                if(Hash(pack)!=current) throw new IOException("Das Spielarchiv wurde inzwischen geaendert.");
                File.Replace(temporary,pack,null,true);ValidateModifiedArchive(pack);
            }
            finally { if(File.Exists(temporary)) File.Delete(temporary);if(File.Exists(canonical)) File.Delete(canonical); }
            return "Komplettes Fahrzeugpaket 1.3.0 installiert. Deine Tastenbelegung bleibt unveraendert.";
        }
        private static void ReconstructOriginal(string source, string destination)
        {
            string hash = Hash(source);
            if (!IsAccepted(hash) && hash != Spec.ModdedPackSha256) throw new InvalidDataException("Unbekannter Ausgangsstand.");
            byte[] header = Convert.FromBase64String(Spec.OriginalHeaderBase64);
            using (var input = new FileStream(source, FileMode.Open, FileAccess.Read, FileShare.Read))
            using (var output = new FileStream(destination, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                if (input.Length < Spec.OriginalPackSize) throw new InvalidDataException("Das Spielarchiv ist unvollstaendig.");
                output.Write(header, 0, header.Length); input.Position = 24;
                long remaining = Spec.OriginalPackSize - 24; byte[] buffer = new byte[1024 * 1024];
                while (remaining > 0)
                {
                    int count = input.Read(buffer, 0, (int)Math.Min(buffer.Length, remaining));
                    if (count == 0) throw new EndOfStreamException();
                    output.Write(buffer, 0, count); remaining -= count;
                }
                output.Flush(true);
            }
            if (Hash(destination) != Spec.OriginalPackSha256) throw new InvalidDataException("Die Pruefung der wiederhergestellten Basis ist fehlgeschlagen. Es wird nichts eingebaut.");
        }
        public static string Restore(string game, Action ensureClosed)
        {
            game = Path.GetFullPath(game); ensureClosed(); CheckGame(game);
            string pack = Path.Combine(game,"data.pack"), current = Hash(pack);
            if (current == Spec.OriginalPackSha256) return "Das Original von Steam-Build " + Spec.GameBuild + " ist bereits aktiv.";
            if (current != Spec.ModdedPackSha256 && !IsAccepted(current)) throw new InvalidDataException("Unbekanntes Spielarchiv. Bitte stattdessen Steam-Dateien pruefen lassen.");
            string temporary = Path.Combine(game,".tk-restore-" + Guid.NewGuid().ToString("N") + ".tmp");
            try
            {
                ReconstructOriginal(pack,temporary);
                string backup = OriginalBackup(game);
                if (File.Exists(backup) && Hash(backup) != Spec.OriginalPackSha256) throw new InvalidDataException("Die Sicherung dieses Builds ist beschaedigt. Sie wird nicht ueberschrieben.");
                Directory.CreateDirectory(BackupDirectory(game));
                if (!File.Exists(backup)) File.Copy(temporary,backup,false);
                ensureClosed(); CheckGame(game);
                if (Hash(pack) != current) throw new IOException("Das Spielarchiv hat sich inzwischen geaendert.");
                File.Replace(temporary,pack,null,true);
                if (Hash(pack) != Spec.OriginalPackSha256) throw new IOException("Die Abschlusspruefung ist fehlgeschlagen.");
            }
            finally { if (File.Exists(temporary)) File.Delete(temporary); }
            return "Original von Steam-Build " + Spec.GameBuild + " wiederhergestellt. Spielstaende und Steuerung bleiben erhalten.";
        }
    }

    internal sealed class SetupForm : Form
    {
        private readonly TextBox folder = new TextBox();
        private readonly Button install = new Button(), restore = new Button(), start = new Button();
        private readonly Label status = new Label();
        private readonly Timer timer = new Timer();
        private bool busy;
        public SetupForm()
        {
            Text = "Dirt Town - Komplettpaket 1.3.0";
            ClientSize = new Size(720, 470);
            AutoScaleMode = AutoScaleMode.Dpi;
            Font = new Font("Segoe UI", 10F);
            BackColor = Color.FromArgb(25, 30, 30);
            ForeColor = Color.White;
            FormBorderStyle = FormBorderStyle.FixedSingle;
            MaximizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            AddLabel("DIRT TOWN KOMPLETTPAKET", 28, 22, 660, 40, 23, true);
            AddLabel("Version 1.3.0 - Fahrzeuge / Steam-Build 27290801", 30, 73, 660, 28, 12, false);
            AddLabel("Bulldozer, Muldenkipper, Radlader und Bagger\nAlle groesseren Schaufeln und Felsgreifer\nDynamit-Radius +50 % (2 -> 3 Meter)", 30, 118, 660, 94, 15, true);
            AddLabel("Spielordner", 30, 228, 660, 24, 10, false);
            folder.Text = Core.FindGameDirectory();
            folder.Location = new Point(30, 255); folder.Size = new Size(540, 30); folder.ReadOnly = true;
            Controls.Add(folder);
            var browse = MakeButton("Auswaehlen", 580, 252, 110, 31, false);
            browse.Click += delegate
            {
                using (var dialog = new FolderBrowserDialog())
                { dialog.Description = "Dirt-Town-Ordner mit dirttown.exe auswaehlen"; dialog.SelectedPath = folder.Text;
                  if (dialog.ShowDialog(this) == DialogResult.OK) folder.Text = dialog.SelectedPath; }
                UpdateState();
            };
            Style(install, "Alles installieren / aktualisieren", 30, 309, 300, 43, true);
            Style(restore, "Original wiederherstellen", 345, 309, 345, 43, false);
            Controls.Add(install); Controls.Add(restore);
            install.Click += async delegate { await Perform(false); };
            restore.Click += async delegate { await Perform(true); };
            Style(start, "Dirt Town starten", 30, 400, 205, 34, false);
            Controls.Add(start);
            start.Click += delegate { try { Process.Start(new ProcessStartInfo("steam://run/5275590") { UseShellExecute = true }); } catch (Exception ex) { MessageBox.Show(this, ex.Message); } };
            status.Location = new Point(30, 367); status.Size = new Size(660, 27); status.ForeColor = Color.FromArgb(180, 203, 188); Controls.Add(status);
            AddLabel("Vor dem Einbau: Spiel speichern und vollstaendig beenden.\nMods und Original werden gesichert. Tastenbelegung bleibt erhalten.\nMultiplayer: dieselbe Version auf beiden PCs installieren.", 252, 403, 440, 60, 9, false);
            timer.Interval = 2000; timer.Tick += delegate { if (!busy) UpdateState(); }; timer.Start();
            FormClosed += delegate { timer.Dispose(); };
            FormClosing += delegate(object sender, FormClosingEventArgs e) { if (busy) e.Cancel = true; };
            var info = MakeButton("Details", 585, 25, 105, 31, false);
            info.Click += delegate
            {
                using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("LIESMICH.txt"))
                using (var reader = new StreamReader(stream, Encoding.UTF8))
                using (var dialog = new Form { Text = "Inhalt und Anleitung", Size = new Size(800,600), StartPosition = FormStartPosition.CenterParent })
                {
                    dialog.Controls.Add(new TextBox { Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical,
                        Dock = DockStyle.Fill, Text = reader.ReadToEnd(), Font = new Font("Segoe UI", 10F) });
                    dialog.ShowDialog(this);
                }
            };
            UpdateState();
        }
        private void AddLabel(string text, int x, int y, int width, int height, float size, bool bold)
        {
            Controls.Add(new Label { Text = text, Location = new Point(x,y), Size = new Size(width,height),
                Font = new Font("Segoe UI", size, bold ? FontStyle.Bold : FontStyle.Regular), ForeColor = Color.White });
        }
        private void Style(Button b, string text, int x, int y, int width, int height, bool primary)
        {
            b.Text = text; b.Location = new Point(x,y); b.Size = new Size(width,height); b.FlatStyle = FlatStyle.Flat;
            b.FlatAppearance.BorderColor = Color.FromArgb(128, 132, 119); b.UseVisualStyleBackColor = false;
            b.BackColor = primary ? Color.FromArgb(239,177,64) : Color.FromArgb(39,47,45);
            b.ForeColor = primary ? Color.FromArgb(25,30,30) : Color.White;
            b.Font = new Font("Segoe UI", 10, primary ? FontStyle.Bold : FontStyle.Regular); b.Cursor = Cursors.Hand;
        }
        private Button MakeButton(string text, int x, int y, int width, int height, bool primary)
        { var b = new Button(); Style(b,text,x,y,width,height,primary); Controls.Add(b); return b; }
        private void UpdateState()
        {
            install.Enabled = restore.Enabled = false;
            if (!File.Exists(Path.Combine(folder.Text, "data.pack"))) { status.Text = "Bitte den passenden Spielordner auswaehlen."; return; }
            try
            {
                Core.EnsureGameClosed(); install.Enabled = true;
                restore.Enabled = true;
                status.Text = "Bereit fuer den neuen Build; Original wird vor dem Einbau gesichert.";
            }
            catch (Exception ex) { status.Text = ex.Message; }
        }
        private async Task Perform(bool undo)
        {
            busy = true; UseWaitCursor = true; install.Enabled = restore.Enabled = start.Enabled = false;
            status.Text = undo ? "Originaldateien werden wiederhergestellt ..." : "Sicherung und Einbau laufen ...";
            string game = folder.Text;
            try
            {
                string result = await Task.Run(() => undo ? Core.Restore(game, Core.EnsureGameClosed) : Core.Install(game, Core.EnsureGameClosed, true));
                MessageBox.Show(this, result, "Dirt Town Komplettpaket", MessageBoxButtons.OK, MessageBoxIcon.Information);
            }
            catch (Exception ex) { MessageBox.Show(this, ex.Message, "Vorgang gestoppt", MessageBoxButtons.OK, MessageBoxIcon.Information); }
            finally { busy = false; UseWaitCursor = false; start.Enabled = true; UpdateState(); }
        }
    }

    internal static class Program
    {
        [STAThread]
        private static int Main(string[] args)
        {
            if (args.Length >= 2 && args[0] == "--self-test") return InstallerTests.Run(args[1], args.Skip(2).ToArray());
            Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false);
            using (var form = new SetupForm())
            {
                if (args.Length == 2 && args[0] == "--preview")
                {
                    form.ShowInTaskbar = false; form.StartPosition = FormStartPosition.Manual; form.Location = new Point(-30000,-30000);
                    form.Show(); Application.DoEvents();
                    using (var image = new Bitmap(form.Width,form.Height)) { form.DrawToBitmap(image,new Rectangle(0,0,image.Width,image.Height)); image.Save(args[1]); }
                    form.Close(); return 0;
                }
                Application.Run(form);
            }
            return 0;
        }
    }
}
