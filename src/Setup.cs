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
[assembly: AssemblyVersion("1.3.2.0")]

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
            if(current==Spec.ModdedPackSha256) return "Das Fahrzeugpaket 1.3.1 ist bereits installiert.";
            if(!IsAccepted(current)) throw new InvalidDataException("Unbekanntes Spielarchiv. Unterstuetzt werden das aktuelle Steam-Original und Fahrzeugpaket 1.3.0 dieses Builds.");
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
            return "Komplettes Fahrzeugpaket 1.3.1 installiert. Deine Tastenbelegung bleibt unveraendert.";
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

    public sealed class DetailRow
    {
        public string Setting { get; set; }
        public string Before { get; set; }
        public string After { get; set; }
        public string Note { get; set; }
    }
    public sealed class DetailSection
    {
        public string Title { get; set; }
        public string Intro { get; set; }
        public DetailRow[] Rows { get; set; }
        public override string ToString() { return Title; }
    }
    public sealed class DetailDocument
    {
        public string Overview { get; set; }
        public string History { get; set; }
        public string Checks { get; set; }
        public DetailSection[] Sections { get; set; }
        public DetailRow[] Technical { get; set; }
        public string FullText { get; set; }
        public static DetailDocument Load()
        {
            using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("Aenderungen.json"))
            using (var reader = new StreamReader(stream,Encoding.UTF8))
            {
                var json = new JavaScriptSerializer { MaxJsonLength = 20*1024*1024 };
                var result = json.Deserialize<DetailDocument>(reader.ReadToEnd());
                if (result.Sections == null || result.Sections.Length < 8 || result.Technical == null || result.Technical.Length == 0)
                    throw new InvalidDataException("Die Aenderungsuebersicht ist unvollstaendig.");
                return result;
            }
        }
    }
    internal sealed class SetupForm : Form
    {
        private readonly TextBox folder = new TextBox(), filter = new TextBox(), technicalFilter = new TextBox();
        private readonly Button install = new Button(), restore = new Button(), start = new Button();
        private readonly Label status = new Label(), intro = new Label();
        private readonly Timer timer = new Timer();
        private readonly TabControl tabs = new TabControl();
        private readonly ListBox categories = new ListBox();
        private readonly DataGridView changes = new DataGridView(), technical = new DataGridView();
        private readonly TextBox selectedValue = new TextBox();
        private readonly DetailDocument document = DetailDocument.Load();
        private bool busy;
        private static readonly Color Canvas = Color.FromArgb(25,30,30), PanelColor = Color.FromArgb(35,42,42), Ink = Color.FromArgb(235,239,233);

        public SetupForm()
        {
            Text = "Dirt Town - Komplettpaket / Installer 1.3.2";
            ClientSize = new Size(1120,790); MinimumSize = new Size(980,710);
            AutoScaleMode = AutoScaleMode.Dpi; Font = new Font("Segoe UI",10F);
            BackColor = Canvas; ForeColor = Ink; StartPosition = FormStartPosition.CenterScreen;
            var shell = new TableLayoutPanel { Dock=DockStyle.Fill, ColumnCount=1, RowCount=3, Padding=new Padding(18) };
            shell.RowStyles.Add(new RowStyle(SizeType.Absolute,83));
            shell.RowStyles.Add(new RowStyle(SizeType.Percent,100));
            shell.RowStyles.Add(new RowStyle(SizeType.Absolute,164));
            Controls.Add(shell);
            var heading = new Label { Dock=DockStyle.Fill, AutoSize=false, Font=new Font("Segoe UI",18F,FontStyle.Bold),
                Text="DIRT TOWN FAHRZEUG-KOMPLETTPAKET\n", ForeColor=Color.FromArgb(239,177,64) };
            var header = new Panel { Dock=DockStyle.Fill };
            heading.Location=new Point(0,0); heading.Size=new Size(1070,38); heading.Anchor=AnchorStyles.Top|AnchorStyles.Left|AnchorStyles.Right;
            header.Controls.Add(heading);
            header.Controls.Add(new Label { Text="Installer 1.3.2  |  Fahrzeugdaten 1.3.1  |  Steam-Build 27290801",
                Location=new Point(0,43),AutoSize=true,ForeColor=Ink });
            shell.Controls.Add(header,0,0);
            tabs.Dock=DockStyle.Fill;tabs.Font=new Font("Segoe UI",9F);tabs.DrawMode=TabDrawMode.OwnerDrawFixed;tabs.SizeMode=TabSizeMode.Fixed;tabs.ItemSize=new Size(225,34);
            tabs.DrawItem+=delegate(object sender,DrawItemEventArgs e){using(var brush=new SolidBrush(e.Index==tabs.SelectedIndex?Color.FromArgb(65,75,65):PanelColor))e.Graphics.FillRectangle(brush,e.Bounds);TextRenderer.DrawText(e.Graphics,tabs.TabPages[e.Index].Text,tabs.Font,e.Bounds,Ink,TextFormatFlags.HorizontalCenter|TextFormatFlags.VerticalCenter);};
            shell.Controls.Add(tabs,0,1);
            TabPage overview=Page("Übersicht"), detailPage=Page("Fahrzeuge im Detail"), technicalPage=Page("Vollständiger Wertevergleich"), history=Page("Versionen & Prüfungen");
            var overviewBox=ReadingBox(document.Overview);overviewBox.Font=new Font("Segoe UI",11F);overview.Controls.Add(overviewBox);
            var split = new SplitContainer { Dock=DockStyle.Fill, FixedPanel=FixedPanel.Panel1, Size=new Size(1060,450), SplitterDistance=215, BackColor=Canvas };
            detailPage.Controls.Add(split);
            categories.Dock=DockStyle.Fill; categories.BackColor=PanelColor;categories.ForeColor=Ink;categories.BorderStyle=BorderStyle.None;
            categories.IntegralHeight=false;categories.ItemHeight=26;categories.Font=new Font("Segoe UI",10F);
            foreach(var section in document.Sections) categories.Items.Add(section);
            split.Panel1.Controls.Add(categories);
            var detailLayout=new TableLayoutPanel { Dock=DockStyle.Fill,ColumnCount=1,RowCount=3,Padding=new Padding(9,0,0,0) };
            detailLayout.RowStyles.Add(new RowStyle(SizeType.Absolute,62));
            detailLayout.RowStyles.Add(new RowStyle(SizeType.Absolute,36));
            detailLayout.RowStyles.Add(new RowStyle(SizeType.Percent,100));
            split.Panel2.Controls.Add(detailLayout);
            intro.Dock=DockStyle.Fill;intro.ForeColor=Ink;intro.Padding=new Padding(2,5,2,2);
            detailLayout.Controls.Add(intro,0,0);ConfigureFilter(filter,"Begriff oder Wert suchen");detailLayout.Controls.Add(FilterRow(filter),0,1);
            ConfigureGrid(changes);detailLayout.Controls.Add(changes,0,2);
            filter.TextChanged+=delegate{ShowSection();};categories.SelectedIndexChanged+=delegate{ShowSection();};
            var techLayout=new TableLayoutPanel { Dock=DockStyle.Fill,ColumnCount=1,RowCount=4 };
            techLayout.RowStyles.Add(new RowStyle(SizeType.Absolute,36));
            techLayout.RowStyles.Add(new RowStyle(SizeType.Absolute,32));
            techLayout.RowStyles.Add(new RowStyle(SizeType.Percent,100));
            techLayout.RowStyles.Add(new RowStyle(SizeType.Absolute,150));technicalPage.Controls.Add(techLayout);
            techLayout.Controls.Add(new Label { Dock=DockStyle.Fill,Text="Alle geänderten Konfigurationswerte gegenüber dem aktuellen Steam-Original. Zeile anklicken: vollständiger Inhalt unten.",ForeColor=Ink },0,0);
            ConfigureFilter(technicalFilter,"Datei, Parameter oder Wert suchen");techLayout.Controls.Add(FilterRow(technicalFilter),0,1);
            ConfigureGrid(technical);techLayout.Controls.Add(technical,0,2);
            selectedValue.Multiline=true;selectedValue.ReadOnly=true;selectedValue.ScrollBars=ScrollBars.Both;selectedValue.WordWrap=false;
            selectedValue.Dock=DockStyle.Fill;selectedValue.BackColor=PanelColor;selectedValue.ForeColor=Ink;selectedValue.Font=new Font("Consolas",9F);
            techLayout.Controls.Add(selectedValue,0,3);
            technicalFilter.TextChanged+=delegate{FillGrid(technical,document.Technical,technicalFilter.Text);};
            technical.SelectionChanged+=delegate{
                if(technical.SelectedRows.Count==0)return;
                var row=technical.SelectedRows[0].Tag as DetailRow;if(row==null)return;
                selectedValue.Text=row.Setting+Environment.NewLine+row.Note+Environment.NewLine+Environment.NewLine+"ORIGINAL:"+Environment.NewLine+row.Before+
                    Environment.NewLine+Environment.NewLine+"IM PAKET:"+Environment.NewLine+row.After;
            };
            history.Controls.Add(ReadingBox(document.History+Environment.NewLine+Environment.NewLine+document.Checks));
            var bottom=new TableLayoutPanel { Dock=DockStyle.Fill,ColumnCount=1,RowCount=4,Padding=new Padding(0,10,0,0) };
            bottom.RowStyles.Add(new RowStyle(SizeType.Absolute,34));bottom.RowStyles.Add(new RowStyle(SizeType.Absolute,42));
            bottom.RowStyles.Add(new RowStyle(SizeType.Absolute,30));bottom.RowStyles.Add(new RowStyle(SizeType.Absolute,34));
            shell.Controls.Add(bottom,0,2);
            var pathRow=new TableLayoutPanel { Dock=DockStyle.Fill,ColumnCount=3,RowCount=1 };
            pathRow.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,92));pathRow.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));pathRow.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,132));
            pathRow.Controls.Add(new Label { Text="Spielordner",Dock=DockStyle.Fill,TextAlign=ContentAlignment.MiddleLeft,ForeColor=Ink },0,0);
            folder.Text=Core.FindGameDirectory();folder.ReadOnly=true;folder.Dock=DockStyle.Fill;folder.BackColor=PanelColor;folder.ForeColor=Ink;pathRow.Controls.Add(folder,1,0);
            var browse=Button("Auswählen",false);pathRow.Controls.Add(browse,2,0);
            browse.Click+=delegate{using(var dialog=new FolderBrowserDialog()){dialog.Description="Dirt-Town-Ordner mit dirttown.exe auswählen";dialog.SelectedPath=folder.Text;if(dialog.ShowDialog(this)==DialogResult.OK)folder.Text=dialog.SelectedPath;}UpdateState();};
            bottom.Controls.Add(pathRow,0,0);
            var actions=new TableLayoutPanel { Dock=DockStyle.Fill,ColumnCount=3,RowCount=1 };
            actions.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,38));actions.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,36));actions.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,26));
            Style(install,"Alles installieren / aktualisieren",true);Style(restore,"Original wiederherstellen",false);Style(start,"Dirt Town starten",false);
            actions.Controls.Add(install,0,0);actions.Controls.Add(restore,1,0);actions.Controls.Add(start,2,0);bottom.Controls.Add(actions,0,1);
            install.Click+=async delegate{await Perform(false);};restore.Click+=async delegate{await Perform(true);};
            start.Click+=delegate{try{Process.Start(new ProcessStartInfo("steam://run/5275590"){UseShellExecute=true});}catch(Exception ex){MessageBox.Show(this,ex.Message);}};
            status.Dock=DockStyle.Fill;status.TextAlign=ContentAlignment.MiddleLeft;status.ForeColor=Color.FromArgb(180,203,188);bottom.Controls.Add(status,0,2);
            var links=new FlowLayoutPanel { Dock=DockStyle.Fill,WrapContents=false };
            var detailsButton=Button("Änderungen ansehen",false);detailsButton.Width=200;detailsButton.Dock=DockStyle.None;detailsButton.Click+=delegate{tabs.SelectedIndex=1;};
            var export=Button("Übersicht als TXT speichern",false);export.Width=235;export.Dock=DockStyle.None;
            export.Click+=delegate{using(var dialog=new SaveFileDialog { Filter="Textdatei (*.txt)|*.txt",FileName="DirtTown-Alle-Aenderungen-1.3.2.txt" }){if(dialog.ShowDialog(this)==DialogResult.OK)File.WriteAllText(dialog.FileName,document.FullText,new UTF8Encoding(true));}};
            links.Controls.Add(detailsButton);links.Controls.Add(export);
            links.Controls.Add(new Label { Text="Spiel vor dem Einbau schließen. Multiplayer: gleiche Fahrzeugdaten auf beiden PCs.",AutoSize=true,Margin=new Padding(10,6,0,0),ForeColor=Ink,Font=new Font("Segoe UI",8.5F) });
            bottom.Controls.Add(links,0,3);
            categories.SelectedIndex=0;FillGrid(technical,document.Technical,"");
            timer.Interval=2000;timer.Tick+=delegate{if(!busy)UpdateState();};timer.Start();
            FormClosed+=delegate{timer.Dispose();};FormClosing+=delegate(object sender,FormClosingEventArgs e){if(busy)e.Cancel=true;};
            UpdateState();
        }
        private TabPage Page(string title)
        { var page=new TabPage(title){BackColor=Canvas,ForeColor=Ink,Padding=new Padding(10)};tabs.TabPages.Add(page);return page; }
        private TextBox ReadingBox(string text)
        { return new TextBox { Multiline=true,ReadOnly=true,ScrollBars=ScrollBars.Vertical,Dock=DockStyle.Fill,Text=text.Replace("\r\n","\n").Replace("\n",Environment.NewLine),BackColor=PanelColor,ForeColor=Ink,BorderStyle=BorderStyle.None,Font=new Font("Segoe UI",10F) }; }
        private void ConfigureFilter(TextBox box,string hint)
        { box.Dock=DockStyle.Fill;box.BackColor=PanelColor;box.ForeColor=Ink;box.AccessibleName=hint;box.Margin=new Padding(0,2,0,6); }
        private Control FilterRow(TextBox box)
        {
            var row=new TableLayoutPanel{Dock=DockStyle.Fill,ColumnCount=2,RowCount=1};
            row.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,62));row.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
            row.Controls.Add(new Label{Text="Suchen:",Dock=DockStyle.Fill,TextAlign=ContentAlignment.MiddleLeft,ForeColor=Ink},0,0);
            row.Controls.Add(box,1,0);return row;
        }
        private void ConfigureGrid(DataGridView grid)
        {
            grid.Dock=DockStyle.Fill;grid.ReadOnly=true;grid.AllowUserToAddRows=grid.AllowUserToDeleteRows=grid.AllowUserToResizeRows=false;
            grid.MultiSelect=false;grid.SelectionMode=DataGridViewSelectionMode.FullRowSelect;grid.RowHeadersVisible=false;
            grid.AutoSizeColumnsMode=DataGridViewAutoSizeColumnsMode.Fill;grid.AutoSizeRowsMode=DataGridViewAutoSizeRowsMode.AllCells;
            grid.BackgroundColor=PanelColor;grid.BorderStyle=BorderStyle.None;grid.EnableHeadersVisualStyles=false;
            grid.ColumnHeadersDefaultCellStyle.BackColor=Color.FromArgb(53,63,61);grid.ColumnHeadersDefaultCellStyle.ForeColor=Ink;
            grid.DefaultCellStyle.BackColor=PanelColor;grid.DefaultCellStyle.ForeColor=Ink;
            grid.DefaultCellStyle.SelectionBackColor=Color.FromArgb(87,92,65);grid.DefaultCellStyle.SelectionForeColor=Color.White;
            grid.DefaultCellStyle.WrapMode=DataGridViewTriState.True;grid.GridColor=Color.FromArgb(68,76,73);
            foreach(string header in new[]{"Änderung / Parameter","Original","Im Paket","Erklärung"})grid.Columns.Add(header,header);
            grid.Columns[0].FillWeight=29;grid.Columns[1].FillWeight=17;grid.Columns[2].FillWeight=17;grid.Columns[3].FillWeight=37;
        }
        private void FillGrid(DataGridView grid,IEnumerable<DetailRow> rows,string search)
        {
            grid.SuspendLayout();grid.Rows.Clear();
            foreach(var row in rows) {
                if(!String.IsNullOrWhiteSpace(search) && ((row.Setting??"")+" "+row.Before+" "+row.After+" "+row.Note).IndexOf(search,StringComparison.OrdinalIgnoreCase)<0)continue;
                int index=grid.Rows.Add(Short(row.Setting,120),Short(row.Before,110),Short(row.After,110),Short(row.Note,220));
                grid.Rows[index].Tag=row;
            }
            grid.ResumeLayout();
        }
        private string Short(string value,int length)
        { value=value??"";return value.Length<=length?value:value.Substring(0,length)+" …"; }
        private void ShowSection()
        { var section=categories.SelectedItem as DetailSection;if(section==null)return;intro.Text=section.Intro;FillGrid(changes,section.Rows,filter.Text); }
        private Button Button(string text,bool primary)
        { var button=new Button();Style(button,text,primary);return button; }
        private void Style(Button b,string text,bool primary)
        {
            b.Text=text;b.Dock=DockStyle.Fill;b.Height=29;b.FlatStyle=FlatStyle.Flat;b.FlatAppearance.BorderColor=Color.FromArgb(128,132,119);
            b.UseVisualStyleBackColor=false;b.BackColor=primary?Color.FromArgb(239,177,64):Color.FromArgb(39,47,45);b.ForeColor=primary?Canvas:Ink;
            b.Font=new Font("Segoe UI",10,primary?FontStyle.Bold:FontStyle.Regular);b.Cursor=Cursors.Hand;b.Margin=new Padding(0,2,8,2);
        }
        private void UpdateState()
        {
            install.Enabled=restore.Enabled=false;
            if(!File.Exists(Path.Combine(folder.Text,"data.pack"))){status.Text="Ordner auswählen zum Installieren. Alle Änderungsdetails sind bereits lesbar.";return;}
            try{Core.EnsureGameClosed();install.Enabled=restore.Enabled=true;status.Text="Bereit. Installer-Anzeige 1.3.2; Fahrzeugdaten unverändert gegenüber 1.3.1.";}
            catch(Exception ex){status.Text=ex.Message;}
        }
        private async Task Perform(bool undo)
        {
            busy=true;UseWaitCursor=true;install.Enabled=restore.Enabled=start.Enabled=false;
            status.Text=undo?"Originaldateien werden wiederhergestellt …":"Sicherung und Einbau laufen …";string game=folder.Text;
            try{string result=await Task.Run(()=>undo?Core.Restore(game,Core.EnsureGameClosed):Core.Install(game,Core.EnsureGameClosed,true));MessageBox.Show(this,result,"Dirt Town Komplettpaket",MessageBoxButtons.OK,MessageBoxIcon.Information);}
            catch(Exception ex){MessageBox.Show(this,ex.Message,"Vorgang gestoppt",MessageBoxButtons.OK,MessageBoxIcon.Information);}
            finally{busy=false;UseWaitCursor=false;start.Enabled=true;UpdateState();}
        }
        public void SelectDetailPreview() { tabs.SelectedIndex=1;categories.SelectedIndex=1; }
        public int CheckUi(string output)
        {
            var log=new List<string>();
            try{
                if(tabs.TabPages.Count!=4 || categories.Items.Count<8)throw new Exception("Bereiche fehlen.");
                categories.SelectedIndex=1;int count=changes.Rows.Count;if(count==0)throw new Exception("Keine Detailwerte.");
                filter.Text="dieser_begriff_existiert_nicht";if(changes.Rows.Count!=0)throw new Exception("Filter greift nicht.");
                filter.Clear();if(changes.Rows.Count!=count)throw new Exception("Filter setzt Werte nicht zurück.");
                categories.SelectedIndex=0;
                if(technical.Rows.Count!=document.Technical.Length)throw new Exception("Wertevergleich unvollständig.");
                technicalFilter.Text="blast.radius";if(technical.Rows.Count!=1)throw new Exception("Dynamitvergleich nicht auffindbar.");technicalFilter.Clear();
                if(document.FullText.Length<5000 || !document.FullText.Contains("25") || !document.Overview.Contains("1.3.1"))throw new Exception("Export/Versionshinweis unvollständig.");
                log.Add("PASS: Vier Tabs, alle Fahrzeugbereiche, Original-/Paketwerte, Suchfilter und vollständiger Rohwertevergleich.");
                log.Add("PASS: Detailansicht und Exporttext verfügbar, Fahrzeugstand 1.3.1 ausdrücklich angezeigt.");
                ShowInTaskbar=false;StartPosition=FormStartPosition.Manual;Location=new Point(-30000,-30000);Show();Application.DoEvents();
                foreach(Control c in new Control[]{folder,install,restore,start,tabs})if(c.Width<=0 || c.Height<=0)throw new Exception("Bedienelement unsichtbar.");
                log.Add("PASS: WinForms-Layout erstellt; Ordnerfeld, Installations-, Wiederherstellungs- und Startschaltfläche vorhanden.");
                File.WriteAllLines(output,log,new UTF8Encoding(true));Close();return 0;
            }catch(Exception ex){log.Add("FAIL: "+ex);File.WriteAllLines(output,log,new UTF8Encoding(true));return 1;}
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
                if (args.Length == 2 && args[0] == "--ui-check") return form.CheckUi(args[1]);
                if (args.Length == 2 && (args[0] == "--preview" || args[0] == "--preview-details"))
                {
                    if (args[0] == "--preview-details") form.SelectDetailPreview();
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
