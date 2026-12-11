using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Web.Script.Serialization;

namespace CompleteModpack
{
    internal static class InstallerTests
    {
        static void Assert(bool condition,string message) { if(!condition) throw new Exception(message); }
        static bool Throws(Action action) { try { action(); return false; } catch { return true; } }
        public static int Run(string parent,string[] arguments)
        {
            parent=Path.GetFullPath(parent); Directory.CreateDirectory(parent);
            string root=Path.Combine(parent,"isolated-"+Guid.NewGuid().ToString("N"));
            string game=Path.Combine(root,"steamapps","common","Dirt Town"); Directory.CreateDirectory(game);
            string profilesRoot=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),"Dirt Town");
            var bindingFiles=Directory.Exists(profilesRoot)?Directory.GetDirectories(profilesRoot).Select(p=>Path.Combine(p,"player","bindings.toml")).Where(File.Exists).ToArray():new string[0];
            var bindingSnapshots=bindingFiles.ToDictionary(p=>p,p=>File.ReadAllBytes(p));
            var log=new List<string>();
            Action<string> note=text=> { log.Add(text); File.WriteAllLines(Path.Combine(parent,"Setup-Pruefbericht.txt"),log,Encoding.UTF8); };
            try
            {
                Assert(arguments.Length==1,"Test fixture JSON missing");
                var sources=new JavaScriptSerializer().Deserialize<Dictionary<string,string>[]>(File.ReadAllText(arguments[0]));
                Assert(sources.Length==1 && Core.Hash(sources[0]["path"])==Core.Spec.OriginalPackSha256,"Current vanilla fixture mismatch");
                string baseDir=Path.GetDirectoryName(sources[0]["path"]);
                string pack=Path.Combine(game,"data.pack"),exe=Path.Combine(game,"dirttown.exe"),backup=Core.OriginalBackup(game);
                File.Copy(Path.Combine(baseDir,"dirttown.exe"),exe); File.Copy(sources[0]["path"],pack);
                Core.Install(game,delegate{},false);
                Assert(Core.Hash(pack)==Core.Spec.ModdedPackSha256 && Core.Hash(backup)==Core.Spec.OriginalPackSha256,"Installation or exact vanilla backup failed");
                Core.Install(game,delegate{},false);
                Assert(Core.Hash(backup)==Core.Spec.OriginalPackSha256,"Repeated installation overwrote original");
                Assert(Throws(()=>Core.Restore(game,delegate{throw new Exception("game running");})),"Running-game guard failed");
                Assert(Core.Hash(pack)==Core.Spec.ModdedPackSha256,"Guard modified archive");
                Core.Restore(game,delegate{}); Core.Restore(game,delegate{});
                Assert(Core.Hash(pack)==Core.Spec.OriginalPackSha256,"Exact original restoration/repeat failed");
                note("PASS: Vanilla build 27290801 -> exact canonical mod archive; exact vanilla backup; repeated install; exact restore/repeat; running-game guard.");
                // Old backups must not interfere with the new build's backup.
                string oldBackupDir=Path.Combine(game,"TK-Komplettpaket-Backup"); Directory.CreateDirectory(oldBackupDir);
                string oldBackup=Path.Combine(oldBackupDir,"data.before-complete.pack"); File.WriteAllText(oldBackup,"synthetic previous-build backup");
                Core.Install(game,delegate{},false);
                Assert(File.ReadAllText(oldBackup)=="synthetic previous-build backup","Old build backup was touched");
                File.Delete(backup); Core.Restore(game,delegate{});
                Assert(Core.Hash(pack)==Core.Spec.OriginalPackSha256 && Core.Hash(backup)==Core.Spec.OriginalPackSha256,"Restore without previous backup failed");
                note("PASS: Build-specific backups leave older backups untouched; original reconstructed even when current-build backup is missing.");
                File.WriteAllText(backup,"corrupt");
                Assert(Throws(()=>Core.Install(game,delegate{},false)) && Core.Hash(pack)==Core.Spec.OriginalPackSha256,"Corrupt backup not rejected");
                File.Delete(backup);
                string manifest=Path.Combine(root,"steamapps","appmanifest_5275590.acf");
                File.WriteAllText(manifest,"\"AppState\" { \"StateFlags\" \"1542\" }");
                Assert(Throws(()=>Core.Install(game,delegate{},false)) && Core.Hash(pack)==Core.Spec.OriginalPackSha256,"Pending Steam update not blocked");
                File.WriteAllText(manifest,"\"AppState\" { \"StateFlags\" \"4\" }");
                using(var lockFile=new FileStream(pack,FileMode.Open,FileAccess.Read,FileShare.Read))
                    Assert(Throws(()=>Core.Install(game,delegate{},false)),"Locked destination not rejected");
                Assert(Core.Hash(pack)==Core.Spec.OriginalPackSha256,"Locked destination failure altered archive");
                using(var append=new FileStream(exe,FileMode.Append)) append.WriteByte(0);
                Assert(Throws(()=>Core.Install(game,delegate{},false)),"Unknown/older/future EXE not rejected");
                File.Copy(Path.Combine(baseDir,"dirttown.exe"),exe,true);
                using(var append=new FileStream(pack,FileMode.Append)) append.WriteByte(0);
                string unknown=Core.Hash(pack);
                Assert(Throws(()=>Core.Install(game,delegate{},false)) && Core.Hash(pack)==unknown,"Unknown archive not rejected unchanged");
                note("PASS: Corrupt backup, pending Steam update, locked destination, changed EXE and unknown archive rejected without altering game archive.");
                File.Copy(sources[0]["path"],pack,true);
                // Recheck the EXE immediately before replacement, after construction.
                int checks=0;
                Assert(Throws(()=>Core.Install(game,delegate{if(++checks==2) File.AppendAllText(exe,"changed-mid-install");},false)),"Concurrent EXE change not rejected");
                Assert(Core.Hash(pack)==Core.Spec.OriginalPackSha256,"Concurrent update overwrote game archive");
                Assert(Directory.GetFiles(game,"*.tmp").Length==0,"Temporary archive not cleaned");
                note("PASS: Concurrent EXE update detected immediately before archive replacement; temporary files cleaned.");
                string steam=Path.Combine(root,"Steam"),library=Path.Combine(root,"External Steam Library");
                string external=Path.Combine(library,"steamapps","common","Dirt Town");
                Directory.CreateDirectory(Path.Combine(steam,"steamapps")); Directory.CreateDirectory(external);
                File.WriteAllBytes(Path.Combine(external,"dirttown.exe"),new byte[0]); File.WriteAllBytes(Path.Combine(external,"data.pack"),new byte[0]);
                File.WriteAllText(Path.Combine(steam,"steamapps","libraryfolders.vdf"),"\"libraryfolders\" { \"1\" { \"path\" \""+library.Replace("\\","\\\\")+"\" } }");
                Assert(Core.FindGameDirectory(new[]{steam},"missing")==external,"Steam discovery failed");
                note("PASS: External Steam library discovery, including spaces and escaped paths.");
                File.Copy(Path.Combine(baseDir,"dirttown.exe"),exe,true);
                Assert(!Core.IsAccepted("0646eafd932afa9cebf4f38b8f9bfad05d5a93ff68cb1c0d64356f3f862b1163"),"Old vanilla accepted");
                Assert(!Core.IsAccepted("79441cd3e8f7c22be9b83db0980e79e80f0deb1f78792c0fdfa5c08a1b485521"),"Old mod accepted");
                note("PASS: Previous-build original and mod archives rejected; no old-build downgrade.");
                File.Copy(Path.Combine(baseDir,"dirttown.exe"),exe,true);
                File.Copy(sources[0]["previous"],pack,true);
                Assert(Core.Hash(pack)==Core.Spec.PreviousPackSha256,"Previous fixture mismatch");
                Core.Install(game,delegate{},false);
                Assert(Core.Hash(pack)==Core.Spec.ModdedPackSha256,"1.3.0 upgrade failed");
                Core.Restore(game,delegate{});
                Assert(Core.Hash(pack)==Core.Spec.OriginalPackSha256,"Upgrade restore failed");
                note("PASS: Actual 1.3.0 -> 1.3.1 upgrade and exact vanilla restoration.");
                foreach(var binding in bindingSnapshots) Assert(File.Exists(binding.Key) && File.ReadAllBytes(binding.Key).SequenceEqual(binding.Value),"Live key bindings changed");
                note("PASS: All install/restore/upgrade operations leave actual local key bindings byte-identical.");
                note("ALL TESTS PASSED. Only isolated copies modified. Native key bindings are preserved. No live-game, driving, loading, rollover, blasting or two-PC multiplayer test performed.");
                Assert(Path.GetFullPath(root).StartsWith(parent.TrimEnd('\\')+"\\",StringComparison.OrdinalIgnoreCase),"Unexpected cleanup path");
                Directory.Delete(root,true); return 0;
            }
            catch(Exception ex) { note("FAIL: "+ex); return 1; }
        }
    }
}
