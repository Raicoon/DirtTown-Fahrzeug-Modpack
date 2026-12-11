"""Repackage the unchanged 1.3.1 vehicle payload with a detailed German installer."""
import os,sys,json,zipfile,hashlib,subprocess,base64,math,urllib.request,re,copy
from pathlib import Path
ROOT=Path(os.environ['RUNNER_TEMP'])/'DetailedInstaller';ROOT.mkdir(exist_ok=True)
WORK=Path(os.environ['GITHUB_WORKSPACE'])
sys.path.insert(0,str(WORK/'src'))
from archive import Archive
VERSION='1.3.2';PREVIOUS_EXE_SHA='ec358a70808dfba0719fe4ce54f560aa3d12ee9afd6f8d18341c661aad555c0f'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def getjson(url):
 with urllib.request.urlopen(url) as r:return json.load(r)
def api(path,method='GET',body=None):
 p=subprocess.run(['gh','api','--method',method,'repos/Raicoon/DirtTown-Fahrzeug-Modpack/'+path]+(['--input','-'] if body else []),input=json.dumps(body) if body else None,check=True,capture_output=True,text=True)
 return json.loads(p.stdout) if p.stdout.strip() else None
def decimal(v):
 if isinstance(v,bool):return 'Ja' if v else 'Nein'
 if isinstance(v,(int,float)):return format(v,'.8g').replace('.',',')
 if isinstance(v,list):return '['+'; '.join(decimal(x) for x in v)+']'
 return str(v)
def at(doc,path):
 for p in path.split('.'):doc=doc[int(p)] if isinstance(doc,list) else doc[p]
 return doc
def eq(a,b):
 if isinstance(a,(int,float)) and isinstance(b,(int,float)):return math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-10)
 if type(a)!=type(b):return False
 if isinstance(a,dict):return a.keys()==b.keys() and all(eq(a[k],b[k]) for k in a)
 if isinstance(a,list):return len(a)==len(b) and all(eq(x,y) for x,y in zip(a,b))
 return a==b
def raw(v):return json.dumps(v,ensure_ascii=False,separators=(', ',': '))
def main():
 previous=ROOT/'previous.exe'
 urllib.request.urlretrieve('https://github.com/Raicoon/DirtTown-Fahrzeug-Modpack/releases/download/v1.3.1/DirtTown-Komplettpaket-1.3.1-Setup.exe',previous)
 assert sha(previous)==PREVIOUS_EXE_SHA
 resources=ROOT/'resources';resources.mkdir(exist_ok=True)
 ps=ROOT/'extract.ps1';ps.write_text(r"""$a=[Reflection.Assembly]::LoadFile($args[0]);foreach($n in @('Payload.zip','Sources.zip','ModManifest.json','LIESMICH.txt')){$s=$a.GetManifestResourceStream($n);$d=[IO.File]::Create((Join-Path $args[1] $n));$s.CopyTo($d);$d.Dispose();$s.Dispose()}""")
 subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ps),str(previous),str(resources)],check=True,capture_output=True)
 payload_sha=sha(resources/'Payload.zip');manifest_sha=sha(resources/'ModManifest.json')
 spec=json.loads((resources/'ModManifest.json').read_text(encoding='utf-8-sig'))
 assert spec['Version']=='1.3.1' and spec['ModdedPackSha256']=='7a14e458ba2c1a69ffa6c0796419840e1fb8aaac59ca562b6f0b01683e0f502d'
 payload=zipfile.ZipFile(resources/'Payload.zip')
 import tomllib
 configs={n:tomllib.loads(payload.read(n).decode('utf-8-sig')) for n in payload.namelist() if n.endswith('.toml')}
 native_record=getjson('https://raw.githubusercontent.com/Raicoon/DirtTown-Fahrzeug-Modpack/codex/vehicle-update-27290801/development/analysis-27290801.json')
 assert native_record['pack_sha256']==spec['OriginalPackSha256'] and native_record['exe_sha256']==spec['ExeSha256']
 native={n:tomllib.loads(v['native']) for n,v in native_record['configs'].items()}
 rigs=getjson('https://raw.githubusercontent.com/Raicoon/DirtTown-Fahrzeug-Modpack/codex/vehicle-update-27290801/development/rig-review-27290801.json')
 native.update({n:tomllib.loads(v) for n,v in rigs.items()})
 sections=[]
 def section(title,intro):
  x={'Title':title,'Intro':intro,'Rows':[]};sections.append(x);return x
 def row(sec,model,path,title,unit='',scale=1,note=''):
  name='rock.toml' if model=='rock' else 'machines/'+model+'.toml'
  a=at(native[name],path);b=at(configs[name],path)
  if scale!=1:a=a*scale;b=b*scale
  before=decimal(a)+((' '+unit) if unit else '');after=decimal(b)+((' '+unit) if unit else '')
  if isinstance(a,(int,float)) and isinstance(b,(int,float)) and a>0 and not math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-10):
   pct=(b/a-1)*100
   note=(('+' if pct>0 else '')+decimal(round(pct,4))+' %. '+note).strip()
  sec['Rows'].append({'Setting':title,'Before':before,'After':after,'Note':note or 'Originalwert beibehalten.'})
 def textrow(sec,title,before,after,note):sec['Rows'].append({'Setting':title,'Before':before,'After':after,'Note':note})
 d=section('Bulldozer','Größeres Fahrzeug und Schild, mehr Schub und Hydraulikkraft. Keine automatische Geradeauskorrektur.')
 textrow(d,'Fahrzeugmodell','100 %','108 %','Fahrzeugkörper in den drei Abmessungen um 8 % vergrößert; Schild separat angepasst.')
 for path,title,unit,scale,note in [
 ('blade.width','Schildbreite','m',1,''),('blade.height','Schildhöhe','m',1,''),('blade.thickness','Schildstärke','m',1,''),
 ('blade.angle_max_deg','Maximaler seitlicher Schildwinkel','°',1,'Voller Winkel bleibt erhalten.'),
 ('drive.power','Motorleistung','kW',.001,''),('drive.rimpull','Zug-/Schubkraft','kN',.001,'Konfigurierter Höchstwert, keine Messung der bewegten Erdmasse.'),
 ('body.mass','Massenparameter Fahrzeugkörper','kg',1,''),('arm.mass','Massenparameter Schildrahmen','kg',1,''),('blade.mass','Massenparameter Schild','kg',1,''),
 ('arm.lift_force','Hubkraft Schild','kN',.001,''),('blade.pitch_force','Kraft zum Neigen des Schilds','kN',.001,''),('blade.tilt_force','Kraft zum seitlichen Kippen','kN',.001,''),
 ('tracks.longitudinal_friction','Kettengrip in Fahrtrichtung','Spielwert',1,''),('tracks.lateral_friction','Seitlicher Kettengrip','Spielwert',1,'Mehr Grip ist keine automatische Lenkkorrektur.'),
 ('drive.turn_speed','Lenkgeschwindigkeit','Spielwert',1,''),('drive.pivot_speed','Drehen auf der Stelle','Spielwert',1,'')]:
  row(d,'dozer',path,title,unit,scale,note)
 h=section('Muldenkipper','Stand 1.3.1: mehr Muldenvolumen durch Breite; Länge und Heckklappenpositionen wieder wie beim Original. Entleerung im Spiel noch nicht bestätigt.')
 textrow(h,'Muldenform / nominelles Volumen','Original','Breite +25 %, Länge/Höhe original','Etwa 25 % mehr geometrisches Volumen. Keine Zusage einer bestimmten zusätzlichen Nutzlast.')
 for path,title,unit,scale,note in [
 ('drive.power','Motorleistung','kW',.001,''),('drive.rimpull','Zugkraft','kN',.001,''),
 ('bed.floor_half_width','Halbe Bodenbreite der Mulde','m',1,'Doppelter Wert entspricht der gesamten Bodenbreite.'),
 ('bed.rail_half_width','Halbe obere Muldenbreite','m',1,''),('bed.front_z','Vordere Muldenbegrenzung','m',1,'Ursprüngliche Länge wiederhergestellt.'),
 ('bed.chute_z','Beginn des Auslaufbereichs','m',1,''),('bed.lip_z','Hintere Auslaufkante','m',1,''),('bed.front_lean_deg','Neigung der vorderen Muldenwand','°',1,''),
 ('bed.tip_max_deg','Maximaler Kippwinkel der Mulde','°',1,'Originalwert; keine steilere Hubbewegung hinzugefügt.'),
 ('bed.tip_force','Kraft des Kippantriebs','kN',.001,''),('bed.tip_rate','Kippgeschwindigkeit','Spielwert',1,''),
 ('bed.mass','Massenparameter Mulde','kg',1,''),('body.mass_front','Masse vorderer Fahrzeugkörper','kg',1,''),('body.mass_rear','Masse hinterer Fahrzeugkörper','kg',1,''),
 ('wheels.track','Spurweite','m',1,''),('wheels.width','Reifenbreite','m',1,''),('wheels.axle_y','Vertikale Achsposition','m',1,'Aufhängung um 0,12 m versetzt. Kein gemessener Schwerpunktwert.'),
 ('bogie.y','Vertikale Pendelachsposition','m',1,'Aufhängung um 0,12 m versetzt.'),
 ('wheels.suspension_freq','Federungsfrequenz','Hz',1,''),('wheels.suspension_damping','Federungsdämpfung','Spielwert',1,''),('wheels.tyre_freq','Reifenfederungsfrequenz','Hz',1,''),('wheels.tyre_damping','Reifendämpfung','Spielwert',1,''),
 ('drive.steer_rate','Lenkgeschwindigkeit','Spielwert',1,''),('drive.roll_max_deg','Rollwinkel der Gelenkverbindung','°',1,'Begrenzt die Gelenkbewegung, garantiert keinen Schutz vor Umkippen.')]:
  row(h,'hauler',path,title,unit,scale,note)
 l=section('Großer Radlader','Mehr Leistung, größere Standardschaufel und höherer oberer Hubwinkel. Zusätzliche Heckmasse und breitere Spur verbessern die konfigurierte Standfestigkeit.')
 textrow(l,'Standardschaufel: Abmessungen / Volumen','100 % / 100 %','108 % / ca. 125,97 %','Arbeitsbereich der Schaufel um 8 % je Richtung vergrößert. Befestigungsbereiche gezielt beibehalten.')
 for path,title,unit,scale,note in [
 ('drive.power','Motorleistung','kW',.001,''),('drive.rimpull','Zugkraft','kN',.001,''),('arm.lift_force','Hubkraft des Arms','kN',.001,''),('arm.tilt_force','Kippkraft der Schaufel','kN',.001,''),
 ('arm.lift_max_deg','Oberer Hubwinkel des Arms','°',1,'Seit Version 1.2.2 enthalten. Keine Verlängerung des Arms.'),
 ('arm.length','Armlänge','m',1,''),('body.mass_rear','Hintere Fahrzeugmasse','kg',1,''),('body.rear_com_z','Hinterer Schwerpunktparameter','m',1,'Gewichtsschwerpunkt des hinteren Körpers weiter nach hinten gesetzt.'),
 ('wheels.track','Spurweite','m',1,''),('wheels.width','Reifenbreite','m',1,''),('wheels.axle_y','Vertikale Achsposition','m',1,'Um 0,12 m versetzt.'),
 ('wheels.hub_y','Vertikale Radnabenposition','m',1,'Um 0,12 m versetzt.'),('wheels.tyre_damping','Reifendämpfung','Spielwert',1,''),
 ('drive.steer_rate','Lenkgeschwindigkeit','Spielwert',1,''),('drive.roll_max_deg','Rollwinkel der Gelenkverbindung','°',1,'Kein gemessener globaler Kippgrenzwinkel.'),
 ('attachments.bucket_mass','Massenparameter Standardschaufel','kg',1,'')]:
  row(l,'large_loader',path,title,unit,scale,note)
 e=section('Bagger','Mehr Motor- und Pumpenleistung, stärkere Hydraulik, verbreiterte Ketten und niedrigere konfigurierte Schwerpunktpositionen. Neue Spielmodellteile bleiben erhalten.')
 for path,title,unit,scale,note in [
 ('drive.power','Motorleistung','kW',.001,''),('drive.rimpull','Zugkraft','kN',.001,''),('arm.pump_power','Hydraulikpumpenleistung','kW',.001,''),
 ('arm.boom_force','Kraft Hauptarm','kN',.001,''),('arm.stick_force','Kraft vorderer Arm','kN',.001,''),('arm.bucket_force','Kraft Schaufelantrieb','kN',.001,''),
 ('body.mass','Massenparameter Unterwagen','kg',1,''),('body.com_y','Schwerpunktparameter Unterwagen (Höhe)','m',1,'Um 0,20 m nach unten gesetzt.'),
 ('body.house_com.1','Schwerpunktparameter Oberwagen (Höhe)','m',1,'Um 0,30 m nach unten gesetzt.'),
 ('body.house_com.2','Schwerpunktparameter Oberwagen (Längsrichtung)','m',1,'Um 0,20 m nach hinten gesetzt.'),
 ('tracks.x','Kettenabstand von der Fahrzeugmitte','m',1,'Ketten und zugehörige Unterwagenteile 15 % breiter.'),
 ('wheels.width','Breite der Laufrollen / Ketteneinheit','m',1,''),
 ('arm.boom_rate','Bewegungsrate des Hauptarms','Spielwert',1,'Bestehende langsamere Armreaktion beibehalten.'),
 ('arm.rise_s','Anlaufzeit des Arms','s',1,'Hydraulik-Abstimmung; keine Änderung persönlicher Tastenbelegungen.')]:
  row(e,'excavator',path,title,unit,scale,note)
 b=section('Schaufeln & Löffel','Arbeits- und Ladegeometrie vergrößert. Geometrisches Volumen und tatsächlich transportierbare Masse sind verschiedene Größen.')
 for model,label,path in [('excavator','Bagger: Standardschaufel','bucket.mass'),('planing_bucket','Bagger: Planierlöffel','bucket.mass'),('rock_bucket','Bagger: Felsschaufel','bucket.mass'),('large_loader','Radlader: Standardschaufel','attachments.bucket_mass'),('loader_planing_bucket','Radlader: Planierlöffel','attachments.bucket_mass'),('loader_rock_bucket','Radlader: Felsschaufel','attachments.bucket_mass')]:
  textrow(b,label+' – Arbeitsbereich','Original','Abmessungen +8 % je Richtung','Ca. +25,97 % geometrisches Volumen; Kupplungs-/Befestigungsbereiche gezielt beibehalten.')
  row(b,model,path,label+' – Massenparameter','kg',1)
 c=section('Felsgreifer','Bewegliche Greiferbaugruppe um 20 % vergrößert; Gelenke und Hydraulikzylinder passend dazu angepasst. Stationärer Montagebereich bleibt erhalten.')
 textrow(c,'Bewegliche Baugruppe','100 %','120 %','Betrifft Rotor und Greiferbacken; keine Vergrößerung des festen Montageblocks.')
 for path,title in [('bucket.width','Arbeitsbreite'),('claw.rotor_mass','Massenparameter Rotor'),('claw.jaw_a_mass','Massenparameter Greiferbacke A'),('claw.jaw_b_mass','Massenparameter Greiferbacke B'),('claw.catch_mass','Massenparameter Fangelement')]:
  row(c,'rock_claw',path,title,'m' if path=='bucket.width' else 'kg')
 t=section('Dynamit','Die vier konfigurierten Wirkungsradien sind gegenüber dem aktuellen Steam-Original um 50 % größer. Sonstige Sprengparameter bleiben bestehen.')
 for path,title in [('blast.radius','Sprengradius'),('blast.crater_radius','Kraterradius'),('blast.soil_radius','Erd-Wirkungsradius'),('blast.rock_soil_radius','Fels-/Erd-Wirkungsradius')]:row(t,'rock',path,title,'m')
 g=section('Kompatibilität & Bedienung','Das Paket ersetzt die bestehenden Fahrzeuge. Installer 1.3.2 erweitert nur die Anzeige; die eingebauten Fahrzeugdaten entsprechen exakt Version 1.3.1.')
 textrow(g,'Unterstütztes Spiel','Steam-Original','Build 27290801 / 0.2.0 5c25db8fe242','Andere Spielexe/Archive werden abgelehnt.')
 textrow(g,'Persönliche Tastenbelegung','Deine Einstellungen','Unverändert','Kein Tastatur-, Maus- oder Controller-Preset enthalten.')
 textrow(g,'Automatische Geradeauskorrektur','Nicht Bestandteil des Originals','Nicht enthalten','Der entfernte Bulldozer-Helfer wird nicht mitinstalliert.')
 textrow(g,'Original wiederherstellen','Steam-Build 27290801','Exakt derselbe Original-Build','Buildbezogene Sicherung und Prüfsummen; kein Zurücksetzen auf einen älteren Spielbuild.')
 textrow(g,'Multiplayer','Gleiche Spielversion erforderlich','Zusätzlich gleiche Fahrzeugdaten auf beiden PCs','Version 1.3.2 enthält dieselben Fahrzeugdaten wie 1.3.1.')
 textrow(g,'Aktuelles Baggermodell','Neuer Tiltrotator / neue Kupplung','Aktuelle Spielteile bleiben erhalten','Native Steuerungs- und Modellkorrekturen des Spielupdates werden weiterverwendet.')
 technical=[]
 def diff(a,b,path,file):
  if eq(a,b):return
  if isinstance(a,dict) and isinstance(b,dict):
   for k in sorted(a.keys()|b.keys()):
    if k not in a:emit(file,path+'.'+k,'<nicht vorhanden>',b[k])
    elif k not in b:emit(file,path+'.'+k,a[k],'<nicht vorhanden>')
    else:diff(a[k],b[k],(path+'.' if path else '')+k,file)
  elif isinstance(a,list) and isinstance(b,list) and len(a)==len(b) and all(isinstance(x,dict) for x in a+b):
   for i,(x,y) in enumerate(zip(a,b)):diff(x,y,path+'['+str(i)+']',file)
  else:emit(file,path,a,b)
 def emit(file,path,a,b):
  technical.append({'Setting':file+' :: '+path,'Before':raw(a),'After':raw(b),'Note':'Technischer Konfigurationswert. Vollständige Werte erscheinen bei Auswahl der Zeile.'})
 for file,after in sorted(configs.items()):
  assert file in native,file
  diff(native[file],after,'',file)
 assert any(x['Setting']=='rock.toml :: blast.radius' and x['After']=='3.0' for x in technical)
 allrows=[copy.deepcopy(r) for sec in sections for r in sec['Rows']]
 sections.insert(0,{'Title':'Alle Bereiche','Intro':'Alle Hauptänderungen mit Originalwert, neuem Wert und Erklärung. Links lässt sich ein Fahrzeugbereich auswählen; oben nach Begriffen oder Werten suchen.','Rows':allrows})
 overview="""ALLE ÄNDERUNGEN DIREKT IN DER EXE

Installer-Version 1.3.2 · Fahrzeugdaten 1.3.1
Passend für Dirt Town Steam-Build 27290801.

Diese EXE zeigt jetzt alle Fahrzeugänderungen ausführlich. Die Fahrzeugdaten sind gegenüber 1.3.1 unverändert.

BULLDOZER
Größerer Fahrzeugkörper, Schild 5,10 × 2,00 m, 450 kW und 900 kN; stärkere Hydraulik und angepasster Kettengrip.

MULDENKIPPER
225 kW, 210 kN, breitere Spur und abgestimmte Aufhängung. Mulde: 25 % mehr nominelles Volumen durch zusätzliche Breite; Länge und Heckklappenpositionen wie beim Original.

GROSSER RADLADER
25 % mehr Motorleistung, 40 % stärkere Hub-/Kipphydraulik, größere Schaufeln, mehr Heckgewicht und 65° oberer Arm-Hubwinkel.

BAGGER UND ANBAUGERÄTE
25 % mehr Motor- und Pumpenleistung, 35 % stärkere Armhydraulik, 15 % breitere Ketten, niedrigere Schwerpunktparameter. Vergrößerte Schaufeln und Löffel; Felsgreifer-Baugruppe +20 %.

DYNAMIT
Sprengradius 2 → 3 m; weitere Erd-/Kraterradien ebenfalls +50 %.

So findest du die Details:
• Fahrzeuge im Detail: lesbare Original-/Paketwerte mit Erklärungen.
• Vollständiger Wertevergleich: alle geänderten TOML-Werte, einschließlich der technischen Geometrie- und Kollisionsdaten.
• Versionen & Prüfungen: Verlauf, geprüfter Umfang und Liste der Paketdateien.
• Übersicht als TXT speichern: die lesbare Gesamtübersicht zum Weitergeben.

Deine persönliche Tastenbelegung bleibt erhalten. Keine automatische Geradeaushilfe enthalten.
Die Muldenentleerung und das Fahrverhalten dieser Fahrzeugdaten sind noch nicht im Spiel bestätigt.
"""
 history="""VERSIONSVERLAUF

1.3.2 – Ausführliche Anzeige im Installer
Neue Übersicht, Fahrzeugbereiche mit Original-/Paketwerten, Suchfilter, vollständiger Konfigurationsvergleich und TXT-Export.
Fahrzeug-Payload und Original-Wiederherstellung unverändert gegenüber 1.3.1.

1.3.1 – Muldenkipper: Entladegeometrie
Vorherige Verlängerung von ca. 11,6 % entfernt. Mulde stattdessen 25 % breiter; ursprüngliche Länge, Höhe und Längspositionen der Heckklappe wiederhergestellt.
Ziel: mögliche Klemmstellen durch die Verlängerung beseitigen. Vollständige Entleerung im Spiel noch nicht bestätigt.

1.3.0 – Anpassung an Steam-Build 27290801
Fahrzeugmodelle und Kollisionsdaten auf den aktuellen Spielstand übertragen. Neues Baggermodell mit absetzbarem Tiltrotator, native Kupplung und neue Spielkorrekturen beibehalten.
Neue Muldenkipper-Modellansteuerung an die breiteren Pendelachsbefestigungen angepasst.

1.2.3 – Bulldozer-Kettengrip
Seitlicher Grip von 1,0 auf 2,4 erhöht. Das war eine Grip-Anpassung; keine automatische Geradeauskorrektur.

1.2.2 – Radlader-Hubhöhe
Oberen Arm-Hubwinkel von 43,925° auf 65° angehoben. Armlänge unverändert.

1.2.1 – Reines Fahrzeug-Komplettpaket
Persönliche Steuerungs-/Preset-Funktionen aus dem Fahrzeuginstaller entfernt. Bestehende Fahrzeug- und Werkzeug-Upgrades zusammengefasst.

Frühere Fahrzeug-Upgrades
Bulldozer vergrößert und verstärkt; Muldenkipper mit größerer Mulde und Stabilitätsabstimmung; großer Radlader sowie Bagger und Werkzeuge verstärkt/vergrößert; Dynamit-Radien auf +50 % angehoben.

Der experimentelle separate Geradeaus-Helfer wurde entfernt und ist in diesem Paket nicht enthalten.
"""
 checks="""PRÜFUNGEN UND GRENZEN

Neu für Installer 1.3.2 geprüft:
• Anzeige und Suchfilter auf einem entfernten Windows-Buildrechner.
• Übersicht, Detailbereiche, Rohwertevergleich und vollständiger TXT-Exporttext.
• Eingebettetes Fahrzeug-Payload ZIP und Manifest byte-identisch zu 1.3.1.
• Installations-/Wiederherstellungslogik als Quelltext identisch zu 1.3.1.

Für den unveränderten Fahrzeugstand 1.3.1 zuvor geprüft:
• Installation auf isolierter Kopie des Steam-Originals.
• Tatsächliches Upgrade von 1.3.0, wiederholte Installation und exakte Original-Wiederherstellung.
• Archivintegrität, Modell-/Kollisionsbezüge und unveränderte andere Fahrzeugressourcen.
• Schutz bei laufendem Spiel, offenen Steam-Updates, Dateisperren und unbekannten Dateien.

Noch nicht bestätigt:
• Vollständiges Entleeren der Mulde im Spiel.
• Tatsächliche Nutzlast, bewegte Erdmasse und beladene Kippgrenzen.
• Fahr-, Lade-, Spreng- und Zwei-PC-Mehrspielertests.

Volumenangaben beschreiben Geometrie. Mehr Volumen garantiert nicht dieselbe prozentuale Steigerung der transportierbaren Masse.
Schwerpunkt-/Stabilitätswerte sind Konfigurationsänderungen; sie verhindern nicht jedes Umkippen.

DATEIEN IM FAHRZEUGPAKET (36)
"""
 checks+='\n'.join(f["Name"]+' — '+str(f["Size"])+' Bytes' for f in spec['Files'])
 checks+='\n\nZielarchiv SHA-256:\n'+spec['ModdedPackSha256']
 full=overview+'\n\n'
 for sec in sections[1:]:
  full+=sec['Title'].upper()+'\n'+sec['Intro']+'\n'
  for r in sec['Rows']:full+=r['Setting']+'\n  Original: '+r['Before']+'\n  Im Paket: '+r['After']+'\n  '+r['Note']+'\n'
  full+='\n'
 full+=history+'\n\n'+checks
 document={'Overview':overview,'History':history,'Checks':checks,'Sections':sections,'Technical':technical,'FullText':full}
 (resources/'Aenderungen.json').write_text(json.dumps(document,ensure_ascii=False),encoding='utf-8')
 (resources/'LIESMICH.txt').write_text(full,encoding='utf-8')
 # The entire previously tested install/restore core must remain unchanged.
 oldsetup=(WORK/'src/Setup-1.3.1.cs.txt').read_text()
 newsetup=(WORK/'src/Setup.cs').read_text()
 oldcore=oldsetup[oldsetup.index('    internal static class Core'):oldsetup.index('    internal sealed class SetupForm')]
 newcore=newsetup[newsetup.index('    internal static class Core'):newsetup.index('    public sealed class DetailRow')]
 assert oldcore==newcore,'Install/restore core changed'
 assert sha(resources/'Payload.zip')==payload_sha and sha(resources/'ModManifest.json')==manifest_sha
 source_files={'Setup.cs':(WORK/'src/Setup.cs').read_bytes(),'InstallerTests.cs':(WORK/'src/InstallerTests.cs').read_bytes(),'Build-Setup.ps1':(WORK/'src/Build-Setup.ps1').read_bytes(),'app.manifest':(WORK/'src/app.manifest').read_bytes(),'Aenderungen.json':(resources/'Aenderungen.json').read_bytes(),'LIESMICH.txt':(resources/'LIESMICH.txt').read_bytes()}
 previous_sources=zipfile.ZipFile(resources/'Sources.zip')
 embedded={n:previous_sources.read(n) for n in previous_sources.namelist()}
 for n,b in source_files.items():embedded['Quellcode/'+n]=b
 embedded['Quellcode/Build-Details-132.py']=Path(__file__).read_bytes()
 previous_sources.close()
 with zipfile.ZipFile(resources/'Sources.zip','w',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(embedded.items()):z.writestr(n,b)
 dist=ROOT/'dist';dist.mkdir(exist_ok=True)
 installer=dist/'DirtTown-Komplettpaket-1.3.2-Setup.exe'
 csc=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
 args=[str(csc),'/nologo','/target:winexe','/platform:x64','/optimize+','/warn:4','/codepage:65001','/out:'+str(installer),'/win32manifest:'+str(WORK/'src/app.manifest')]
 for d in ('System.dll','System.Core.dll','System.Drawing.dll','System.Windows.Forms.dll','System.Web.Extensions.dll','System.IO.Compression.dll','System.IO.Compression.FileSystem.dll'):args+=['/reference:'+d]
 for n in ('Payload.zip','Sources.zip','ModManifest.json','LIESMICH.txt','Aenderungen.json'):args+=['/resource:'+str(resources/n)+','+n]
 args +=[str(WORK/'src/Setup.cs'),str(WORK/'src/InstallerTests.cs')]
 subprocess.run(args,check=True)
 subprocess.run([str(installer),'--ui-check',str(dist/'ui-tests.txt')],check=True)
 subprocess.run([str(installer),'--preview',str(dist/'Installer-Uebersicht.png')],check=True)
 subprocess.run([str(installer),'--preview-details',str(dist/'Installer-Details.png')],check=True)
 # Read resources back from the new assembly, not merely from the staging directory.
 verify=ROOT/'verify';verify.mkdir(exist_ok=True)
 subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ps),str(installer),str(verify)],check=True,capture_output=True)
 assert sha(verify/'Payload.zip')==payload_sha and sha(verify/'ModManifest.json')==manifest_sha
 with zipfile.ZipFile(verify/'Payload.zip') as z:
  assert len(z.namelist())==36
  for f in spec['Files']:assert hashlib.sha256(z.read(f['Name'])).hexdigest()==f['Sha256']
 (dist/'Alle-Aenderungen.txt').write_text(full,encoding='utf-8-sig')
 (dist/'Aenderungen.json').write_bytes((resources/'Aenderungen.json').read_bytes())
 (dist/'ModManifest.json').write_bytes((resources/'ModManifest.json').read_bytes())
 with zipfile.ZipFile(dist/'DirtTown-Komplettpaket-1.3.2-Source.zip','w',zipfile.ZIP_DEFLATED) as z:
  for n,b in source_files.items():z.writestr(n,b)
  z.write(Path(__file__),'Build-Details-132.py')
 result={'installer_version':'1.3.2','vehicle_data_version':'1.3.1','game_build':'27290801','installer_sha256':sha(installer),'installer_size':installer.stat().st_size,'payload_zip_sha256':payload_sha,'manifest_sha256':manifest_sha,'target_archive_sha256':spec['ModdedPackSha256'],'install_restore_core_identical':True,'payload_and_manifest_identical':True,'curated_sections':len(sections)-1,'curated_rows':len(allrows),'technical_changed_values':len(technical),'ui_tests':'PASS','new_gameplay_changes':False,'installation_tests':'unchanged vehicle/core tests previously passed in 1.3.1; not rerun without private game fixture'}
 (dist/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
 (dist/'SHA256SUMS.txt').write_text(result['installer_sha256']+'  '+installer.name+'\n')
 # Preview contains only the isolated runner UI, no private user desktop or game.
 summary={'status':'success','result':result,'overview_png_base64':base64.b64encode((dist/'Installer-Uebersicht.png').read_bytes()).decode(),'details_png_base64':base64.b64encode((dist/'Installer-Details.png').read_bytes()).decode()}
 report_path='contents/development/details-build-result.json'
 current_report=api(report_path+'?ref=codex%2Fdetailed-installer')
 api(report_path,'PUT',{'message':'Record detailed installer validation and isolated UI previews','branch':'codex/detailed-installer','sha':current_report['sha'],'content':base64.b64encode(json.dumps(summary).encode()).decode()})
if __name__=='__main__':main()
