// Native additive mod installer. Never patches the game executable, packs or bindings.
using System;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Text;
using System.Reflection;
using System.Security.Cryptography;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Windows.Forms;

static class Program {
    const string Id = "raicoon_cat_d11";
    static string Hash(Stream s) { using(var h=SHA256.Create()) return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant(); }
    static string HashFile(string p) { using(var s=File.OpenRead(p)) return Hash(s); }
    static Stream Resource(string n) {
        var s=Assembly.GetExecutingAssembly().GetManifestResourceStream(n);
        if(s==null) throw new InvalidDataException("Installer-Ressource fehlt: "+n); return s;
    }
    static Dictionary<string,string> Inventory() {
        var files=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
        using(var s=Resource("payload.sha256")) using(var r=new StreamReader(s,Encoding.UTF8))
            while(!r.EndOfStream) {
                var line=r.ReadLine(); if(String.IsNullOrWhiteSpace(line)) continue;
                if(line.Length<67 || line.Substring(64,2)!="  ") throw new InvalidDataException("Dateiliste ungueltig.");
                string name=line.Substring(66);
                if(Path.GetFileName(name)!=name || name.IndexOfAny(new char[]{'/','\\',':'})>=0 || name=="." || name=="..")
                    throw new InvalidDataException("Dateiname ungueltig.");
                files.Add(name,line.Substring(0,64));
            }
        if(!files.ContainsKey("mod.toml") || !files.ContainsKey("d_eleven.mesh")) throw new InvalidDataException("Mod-Paket unvollstaendig.");
        return files;
    }
    static void CheckProfile(string profile,bool test=false) {
        profile=Path.GetFullPath(profile);
        if(!Directory.Exists(profile)) throw new DirectoryNotFoundException("Dirt-Town-Profil fehlt.");
        var leaf=Path.GetFileName(profile.TrimEnd(Path.DirectorySeparatorChar));
        if(!leaf.All(Char.IsDigit) || leaf.Length<1) throw new InvalidDataException("Bitte den numerischen Profilordner waehlen.");
        if(!test) {
            var root=Path.GetFullPath(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),"Dirt Town"));
            if(!String.Equals(Path.GetDirectoryName(profile.TrimEnd(Path.DirectorySeparatorChar)),root,StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Das Profil muss direkt unter AppData\\Roaming\\Dirt Town liegen.");
            if(Process.GetProcessesByName("dirttown").Length>0 || Process.GetProcessesByName("Dirt Town").Length>0)
                throw new InvalidOperationException("Bitte Dirt Town speichern und vollstaendig beenden.");
        }
        foreach(string p in new[]{profile,Path.Combine(profile,"mods"),Path.Combine(profile,"mods",Id)})
            if(Directory.Exists(p) && (File.GetAttributes(p)&FileAttributes.ReparsePoint)!=0)
                throw new InvalidDataException("Dieser Zielordner ist eine Verknuepfung.");
    }
    static void Verify(string folder,Dictionary<string,string> inv) {
        var actual=Directory.GetFiles(folder).Select(Path.GetFileName).ToArray();
        if(Directory.GetDirectories(folder).Length!=0 || actual.Length!=inv.Count) throw new InvalidDataException("Dateiliste stimmt nicht.");
        foreach(var f in inv)
            if(!File.Exists(Path.Combine(folder,f.Key)) || HashFile(Path.Combine(folder,f.Key))!=f.Value)
                throw new InvalidDataException("Dateipruefung fehlgeschlagen: "+f.Key);
        var manifest=File.ReadAllText(Path.Combine(folder,"mod.toml"));
        if(!manifest.Contains("id = \""+Id+"\"")) throw new InvalidDataException("Falsche Mod-ID.");
    }
    static void CheckOwned(string target) {
        if(!Directory.Exists(target)) return;
        string m=Path.Combine(target,"mod.toml");
        if(!File.Exists(m) || !File.ReadAllText(m).Contains("id = \""+Id+"\""))
            throw new InvalidDataException("Im Ziel liegt ein anderer Mod. Er wird nicht ueberschrieben.");
    }
    static string BackupName(string profile) {
        string parent=Path.Combine(profile,"mod_backups",Id);
        Directory.CreateDirectory(parent);
        return Path.Combine(parent,DateTime.UtcNow.ToString("yyyyMMdd-HHmmss")+"-"+Guid.NewGuid().ToString("N").Substring(0,8));
    }
    public static string Install(string profile,bool test=false,bool failAfterBackup=false) {
        CheckProfile(profile,test);
        var inv=Inventory();
        string mods=Path.Combine(profile,"mods"); Directory.CreateDirectory(mods);
        string target=Path.Combine(mods,Id);
        CheckOwned(target);
        string stage=Path.Combine(profile,"d11-stage-"+Guid.NewGuid().ToString("N"));
        string backup=null;bool movedNew=false;
        try {
            Directory.CreateDirectory(stage);
            using(var s=Resource("payload.zip")) using(var zip=new ZipArchive(s,ZipArchiveMode.Read,false)) {
                if(zip.Entries.Count!=inv.Count) throw new InvalidDataException("ZIP-Dateiliste stimmt nicht.");
                var seen=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                foreach(var e in zip.Entries) {
                    if(!inv.ContainsKey(e.FullName) || e.FullName!=e.Name || !seen.Add(e.FullName) || e.Length>16*1024*1024)
                        throw new InvalidDataException("Unerwartete ZIP-Datei.");
                    using(var src=e.Open()) using(var dst=new FileStream(Path.Combine(stage,e.Name),FileMode.CreateNew,FileAccess.Write))
                        src.CopyTo(dst);
                }
            }
            Verify(stage,inv);
            if(Directory.Exists(target)) { backup=BackupName(profile);Directory.Move(target,backup); }
            if(failAfterBackup) throw new IOException("Absichtlicher Selbsttestfehler.");
            Directory.Move(stage,target); movedNew=true;
            Verify(target,inv);
            return backup;
        } catch {
            if(movedNew && Directory.Exists(target)) {
                // Keep failed installation for inspection outside the game's mod scan.
                Directory.Move(target,BackupName(profile)+"-failed");
            }
            if(backup!=null && Directory.Exists(backup) && !Directory.Exists(target)) Directory.Move(backup,target);
            throw;
        } finally {
            // Stage is our fresh isolated GUID folder, containing only checked payload names.
            if(Directory.Exists(stage)) Directory.Delete(stage,true);
        }
    }
    static string Remove(string profile,bool test=false) {
        CheckProfile(profile,test);string target=Path.Combine(profile,"mods",Id);CheckOwned(target);
        if(!Directory.Exists(target)) return null;
        string backup=BackupName(profile);Directory.Move(target,backup);return backup;
    }
    static string[] Profiles() {
        string root=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),"Dirt Town");
        return Directory.Exists(root)?Directory.GetDirectories(root).Where(p=>Path.GetFileName(p).All(Char.IsDigit)).OrderBy(p=>p).ToArray():new string[0];
    }
    static Dictionary<string,string> Snapshot(string root) {
        return Directory.GetFiles(root,"*",SearchOption.AllDirectories).ToDictionary(p=>p.Substring(root.Length),p=>HashFile(p));
    }
    static void Assert(bool b,string text) { if(!b)throw new Exception("TEST FAILED: "+text);Console.WriteLine("PASS: "+text); }
    static int SelfTest() {
        string root=Path.Combine(Path.GetTempPath(),"D11InstallerTests-"+Guid.NewGuid().ToString("N"));
        string profile=Path.Combine(root,"123456789");
        Directory.CreateDirectory(Path.Combine(profile,"mods","unrelated"));
        Directory.CreateDirectory(Path.Combine(profile,"saves"));
        File.WriteAllText(Path.Combine(profile,"mods","unrelated","mod.toml"),"unrelated mod sentinel");
        File.WriteAllText(Path.Combine(profile,"bindings.toml"),"original bindings sentinel");
        File.WriteAllText(Path.Combine(profile,"saves","keep.save"),"save sentinel");
        var before=Snapshot(profile);var inventory=Inventory();
        Install(profile,true);Verify(Path.Combine(profile,"mods",Id),inventory);
        Assert(File.Exists(Path.Combine(profile,"mods",Id,"mod.toml")),"first install");
        string backup=Install(profile,true);
        Assert(backup!=null && Directory.Exists(backup) && !backup.Contains(Path.Combine("mods",Id)),"repeat install backs up outside mods");
        Assert(Directory.GetDirectories(Path.Combine(profile,"mods")).Length==2,"no duplicate mod ID directory");
        try {Install(profile,true,true);throw new Exception("fault not raised");} catch(IOException) {}
        Verify(Path.Combine(profile,"mods",Id),inventory);Assert(true,"transaction rolls back after replacement fault");
        Remove(profile,true);Assert(!Directory.Exists(Path.Combine(profile,"mods",Id)),"uninstall moves only own mod to backup");
        foreach(var kv in before) Assert(File.Exists(profile+kv.Key) && HashFile(profile+kv.Key)==kv.Value,"unchanged "+kv.Key);
        Directory.CreateDirectory(Path.Combine(profile,"mods",Id));File.WriteAllText(Path.Combine(profile,"mods",Id,"mod.toml"),"different mod");
        bool guarded=false;try {Install(profile,true);}catch(InvalidDataException){guarded=true;}
        Assert(guarded,"foreign target refused");
        Console.WriteLine("Self-test workspace: "+root);
        return 0;
    }
    static Form Window() {
        var f=new Form{Text="Dirt Town - Cat D11 U | Raicoon",Size=new Size(850,690),StartPosition=FormStartPosition.CenterScreen,
            BackColor=Color.FromArgb(25,29,33),ForeColor=Color.White,Font=new Font("Segoe UI",10),MinimumSize=new Size(850,690)};
        var title=new Label{Text="CAT D11 U",Font=new Font("Segoe UI",25,FontStyle.Bold),Location=new Point(24,18),AutoSize=true,ForeColor=Color.Gold};
        f.Controls.Add(title);
        var info=new Label{Location=new Point(26,78),Size=new Size(778,318),Text=
            "Zusaetzlicher Fahrzeug-Mod 0.1.0 - eigenstaendiges D11-Modell\r\n\r\n"+
            "634 kW Nettoleistung | 106.824 kg Einsatzgewicht\r\n"+
            "6,34 m U-Schild | 2,896 m Spurweite | 710 mm Kettenplatten\r\n"+
            "Bewegliches Schild: heben, neigen und kippen\r\n"+
            "Beweglicher Einzelzahn-Heckaufreisser, animierte Ketten und Laufrollen\r\n"+
            "Eigene Kabine, Innenansicht und synthetisch erzeugte Motorsounds\r\n\r\n"+
            "Nur dieser neue Mod-Ordner wird installiert. Andere Fahrzeuge,\r\n"+
            "Spielarchive, Spielstaende und allgemeine Tastenbelegung bleiben erhalten.\r\n\r\n"+
            "Status: Offline-Pruefungen bestanden; der Test im Spiel ist noch offen.\r\n"+
            "Inoffizieller Fan-Mod; kein offizielles Caterpillar-Produkt."};
        f.Controls.Add(info);
        var label=new Label{Text="Dirt-Town-Profil (automatisch erkannt):",Location=new Point(26,405),AutoSize=true};f.Controls.Add(label);
        var profiles=new ComboBox{Location=new Point(26,435),Size=new Size(778,30),DropDownStyle=ComboBoxStyle.DropDownList};
        profiles.Items.AddRange(Profiles());if(profiles.Items.Count>0)profiles.SelectedIndex=0;
        f.Controls.Add(profiles);
        var status=new Label{Location=new Point(26,482),Size=new Size(778,67),Text=profiles.Items.Count>0?
            "Vor der Installation bitte Dirt Town speichern und beenden.\r\nDanach im Spiel unter MODS aktivieren und am Fahrzeughaendler pruefen.":
            "Noch kein Spielprofil gefunden. Dirt Town einmal starten und beenden,\r\ndann diesen Installer erneut oeffnen.",ForeColor=Color.LightGray};f.Controls.Add(status);
        var install=new Button{Text="D11 installieren / aktualisieren",Location=new Point(26,563),Size=new Size(320,48),
            BackColor=Color.Gold,ForeColor=Color.Black,FlatStyle=FlatStyle.Flat,Enabled=profiles.Items.Count>0};
        var remove=new Button{Text="D11 entfernen",Location=new Point(360,563),Size=new Size(190,48),
            BackColor=Color.FromArgb(60,66,72),ForeColor=Color.White,FlatStyle=FlatStyle.Flat,Enabled=profiles.Items.Count>0};
        var open=new Button{Text="Mod-Ordner oeffnen",Location=new Point(564,563),Size=new Size(240,48),
            BackColor=Color.FromArgb(60,66,72),ForeColor=Color.White,FlatStyle=FlatStyle.Flat,Enabled=profiles.Items.Count>0};
        install.Click+=(o,e)=>{try {var backup=Install((string)profiles.SelectedItem);status.Text="D11 installiert. Im Spiel MODS oeffnen, aktivieren / neu laden.\r\n"+(backup==null?"":"Vorheriger D11 wurde ausserhalb des Mod-Ordners gesichert.");status.ForeColor=Color.LightGreen;}
            catch(Exception ex){MessageBox.Show(f,ex.Message,"Installation",MessageBoxButtons.OK,MessageBoxIcon.Error);}};
        remove.Click+=(o,e)=>{try{var b=Remove((string)profiles.SelectedItem);status.Text=b==null?"D11 war nicht installiert.":"D11 entfernt und als Sicherung ausserhalb von mods abgelegt.";}
            catch(Exception ex){MessageBox.Show(f,ex.Message,"Entfernen",MessageBoxButtons.OK,MessageBoxIcon.Error);}};
        open.Click+=(o,e)=>{var p=Path.Combine((string)profiles.SelectedItem,"mods");Directory.CreateDirectory(p);Process.Start("explorer.exe",p);};
        f.Controls.AddRange(new Control[]{install,remove,open});return f;
    }
    [STAThread] static int Main(string[] args) {
        try {
            if(args.Length==1 && args[0]=="--self-test")return SelfTest();
            Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
            using(var f=Window()) {
                if(args.Length==2 && args[0]=="--screenshot") {f.Show();Application.DoEvents();using(var b=new Bitmap(f.Width,f.Height)){f.DrawToBitmap(b,new Rectangle(0,0,f.Width,f.Height));b.Save(args[1]);}return 0;}
                Application.Run(f);
            } return 0;
        } catch(Exception ex) {Console.Error.WriteLine(ex.ToString());return 1;}
    }
}
