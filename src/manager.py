"""Windows launcher operations. The game is never patched in place while open."""
import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path
from halifax import ROOT, digest, require, replace
from river import HASHES, compile_pack

STOCK='Original'
MOD='Halifax'
GAME='Cast n Chill'
APP='Tides of the Halifax'
VERSION='1.3.1(174)-steam-windows'
BUILD='1.0.0'
JOURNAL=re.compile(r'journal[0-9]+(?:\.bak)?$',re.I)


def steam_game():
    import winreg
    roots=[]
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam') as key:
            roots.append(Path(winreg.QueryValueEx(key,'SteamPath')[0]))
    except OSError:
        pass
    roots.append(Path(os.environ.get('ProgramFiles(x86)',r'C:\Program Files (x86)'))/'Steam')
    for steam in roots.copy():
        vdf=steam/'steamapps'/'libraryfolders.vdf'
        if vdf.is_file():
            roots.extend(Path(s.replace('\\\\','\\')) for s in re.findall(r'"path"\s+"([^"]+)"',vdf.read_text(encoding='utf8',errors='replace')))
    return next((p/'steamapps'/'common'/GAME for p in roots if (p/'steamapps'/'common'/GAME/'castnchill.exe').is_file()),None)


def running():
    import csv
    out=subprocess.check_output([str(Path(os.environ['SystemRoot'])/'System32'/'tasklist.exe'),'/NH','/FO','CSV','/FI','IMAGENAME eq castnchill.exe'],creationflags=subprocess.CREATE_NO_WINDOW)
    return any(row and row[0].lower()=='castnchill.exe' for row in csv.reader(out.decode('latin1').splitlines()))


def quiet():
    require(not running(),'Quit Cast n Chill and wait for Steam Cloud to finish syncing.')


def journals(folder):
    return {p.name:p.read_bytes() for p in folder.glob('*') if JOURNAL.fullmatch(p.name) and p.is_file()}


def write_snapshot(folder, data):
    folder.mkdir(parents=True,exist_ok=False)
    for k,b in data.items():
        require(JOURNAL.fullmatch(k),'Invalid journal name')
        (folder/k).write_bytes(b)
    (folder/'index.json').write_text(json.dumps({k:digest(b) for k,b in data.items()}))
    require(read_snapshot(folder)==data,'Save backup failed verification')


def read_snapshot(folder):
    data=journals(folder)
    require({k:digest(b) for k,b in data.items()}==json.loads((folder/'index.json').read_text()),'Save backup is incomplete. No changes made.')
    return data


class Manager:
    def __init__(self,root,home,saves,guard=quiet):
        self.root,self.home,self.saves,self.guard=root,home,saves,guard
        self.files={k:root/k.relative_to(ROOT) for k in HASHES}
        self.backups=home/'Backups'
        self.history=home/'profiles.json'
        self.pending=home/'switch.json'
        self.stamp=home/'build.txt'

    def active(self):
        require((self.root/'castnchill.exe').is_file(),'Select the folder containing castnchill.exe.')
        require((self.root/'version.txt').read_text().strip()==VERSION,'Unsupported game version. This release needs Steam 1.3.1 (174).')
        states,fresh=set(),0
        for k,p in self.files.items():
            h=digest(p.read_bytes())
            marker=p.with_suffix('.halifax-sha256')
            if h==HASHES[k]:
                states.add(STOCK)
                # A file this release manages that an older expansion left alone.
                backup=p.with_suffix(".halifax-original")
                fresh+=not marker.exists() or ((not backup.exists() or digest(backup.read_bytes())==h) and
                    (h in marker.read_text().split() or not self.stamp.exists() or self.stamp.read_text().strip()!=BUILD))
            else:
                backup=p.with_suffix('.halifax-original')
                require(marker.is_file() and h in marker.read_text().split() and backup.is_file() and digest(backup.read_bytes())==HASHES[k], 'Unrecognized file or missing backup: '+p.name)
                states.add(MOD)
        if states=={STOCK,MOD} and fresh==sum(digest(p.read_bytes())==HASHES[k] for k,p in self.files.items()):
            return MOD
        require(len(states)==1,'Mixed game files. Check the installation before playing.')
        return states.pop()

    def stale(self):
        """True when an expansion built by an older release is active."""
        return self.active()==MOD and (not self.stamp.exists() or self.stamp.read_text().strip()!=BUILD
                                        or any(digest(p.read_bytes())==HASHES[k] for k,p in self.files.items())
                                        or any(not p.with_suffix('.halifax-sha256').exists() for p in self.files.values()))

    def refresh(self,progress=lambda x:None):
        """Rebuild an older active expansion from the original files. Journals are left as they are."""
        self.guard()
        require(not self.pending.exists(),'An interrupted switch needs recovery.')
        if not self.stale():return
        progress('Updating Halifax River to '+BUILD+'…')
        old={k:p.read_bytes() for k,p in self.files.items()}
        source={}
        for k,p in self.files.items():
            backup=p.with_suffix('.halifax-original')
            if not backup.exists():
                require(digest(old[k])==HASHES[k],'Original backup missing: '+p.name)
                replace(backup,old[k])
            source[k]=backup.read_bytes()
            require(digest(source[k])==HASHES[k],'Original backup differs')
        output=compile_pack(source)
        self.guard()
        for k,p in self.files.items():
            require(p.read_bytes()==old[k],'Game changed during update')
            marker=p.with_suffix('.halifax-sha256')
            # Accept the old and new file while this one is replaced, so a crash leaves a known state.
            known=[digest(old[k])]
            replace(marker,' '.join(known+[digest(output[k])]).encode())
            replace(p,output[k])
            replace(marker,digest(output[k]).encode())
        require(self.active()==MOD,'Update verification failed')
        replace(self.stamp,BUILD.encode())

    def snapshot(self,label,data):
        name=datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'-'+label
        write_snapshot(self.backups/name,data)
        return name

    def profiles(self):
        return json.loads(self.history.read_text()) if self.history.exists() else {}

    def profile(self,name):
        require(Path(name).name==name and name not in ('','.','..'),'Invalid backup name')
        return read_snapshot(self.backups/name)

    def desired(self,target,profiles,now):
        if target in profiles:
            return self.profile(profiles[target])
        if target==MOD:
            return now
        raise ValueError('No original save backup found. Choose a verified original backup before switching.')

    def change_saves(self,before,after):
        self.saves.mkdir(parents=True,exist_ok=True)
        require(journals(self.saves)==before,'Journals changed during the switch. Wait for Steam Cloud.')
        for k,b in after.items():
            if before.get(k)!=b:
                self.guard()
                replace(self.saves/k,b)
        for k in before.keys()-after.keys():
            self.guard()
            # Archive extra slots outside Steam Cloud instead of deleting them.
            dest=self.backups/('Archived-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
            dest.mkdir(parents=True)
            os.replace(self.saves/k,dest/k)
        require(journals(self.saves)==after,'Save verification failed')

    def originals(self):
        return {k:p.with_suffix('.halifax-original').read_bytes() for k,p in self.files.items()}

    def sources(self):
        """The stock bytes of every managed file: its backup, or the file itself while it is still stock."""
        out={}
        for k,p in self.files.items():
            b=p.with_suffix('.halifax-original')
            out[k]=b.read_bytes() if b.exists() else p.read_bytes()
            require(digest(out[k])==HASHES[k],'Original backup differs')
        return out

    def recover(self):
        self.guard()
        state=json.loads(self.pending.read_text())
        old=self.profile(state['before'])
        new=self.profile(state['after'])
        current=journals(self.saves)
        require(all(v in (old.get(k),new.get(k)) for k,v in current.items()),'A save changed outside Tides. Keep the backups and inspect it before recovery.')
        for k,p in self.files.items():
            stock=p.with_suffix('.halifax-original')
            mod=p.with_suffix('.halifax-sha256')
            require(digest(stock.read_bytes())==HASHES[k] and digest(p.read_bytes()) in (HASHES[k],*mod.read_text().split()),'Game update detected. Recovery stopped.')
        for k,p in self.files.items():
            self.guard()
            previous=p.with_suffix('.halifax-original') if state['mode']==STOCK else p.with_suffix('.halifax-return')
            data=previous.read_bytes()
            require(digest(data)==state['hashes'][p.name],'Recovery file changed')
            replace(p,data)
        self.change_saves(current,old)
        replace(self.history,json.dumps(state['profiles']).encode())
        require(self.active()==state['mode'],'Recovery failed')
        self.pending.rename(self.backups/(state['before']+'-recovered.json'))

    def switch(self,target,progress=lambda x:None):
        self.guard()
        require(not self.pending.exists(),'An interrupted switch needs recovery.')
        self.refresh(progress)
        mode=self.active()
        if mode==target:return
        require(target in (STOCK,MOD),'Unknown mode')
        profiles=self.profiles()
        now=journals(self.saves)
        if mode==STOCK:
            require(not any(b'halifax-' in b for b in now.values()),'A Halifax journal is in the original slot. Restore a clean original backup first.')
        after=self.desired(target,profiles,now)
        if target==STOCK:
            require(not any(b'halifax-' in b for b in after.values()),'The original backup contains Halifax data.')
        progress('Backing up journals…')
        before_name=self.snapshot(mode,now)
        after_name=self.snapshot(target,after)
        old={k:p.read_bytes() for k,p in self.files.items()}
        if target==MOD:
            progress('Building six locations from your game files…')
            output=compile_pack(old)
        else:
            output=self.originals()
        self.guard()
        require(self.active()==mode and journals(self.saves)==now,'Game files or journals changed. Try again.')
        for k,p in self.files.items():
            if mode==STOCK:
                backup=p.with_suffix('.halifax-original')
                if not backup.exists():
                    replace(backup,old[k])
                require(digest(backup.read_bytes())==HASHES[k],'Original backup differs')
                replace(p.with_suffix('.halifax-sha256'),digest(output[k]).encode())
            else:
                require(digest(output[k])==HASHES[k],'Original backup differs')
                replace(p.with_suffix('.halifax-return'),old[k])
        state=dict(mode=mode,before=before_name,after=after_name,profiles=profiles,
                   hashes={p.name:digest(old[k]) for k,p in self.files.items()})
        replace(self.pending,json.dumps(state).encode())
        try:
            progress('Switching to '+target+' and verifying files…')
            for k,b in output.items():
                self.guard()
                p=self.files[k]
                require(p.read_bytes()==old[k],'Game changed during switch')
                replace(p,b)
            self.change_saves(now,after)
            require(self.active()==target,'File verification failed')
            profiles[mode]=before_name
            profiles[target]=after_name
            replace(self.history,json.dumps(profiles).encode())
            if target==MOD:replace(self.stamp,BUILD.encode())
            self.pending.rename(self.backups/(before_name+'-completed.json'))
        except Exception:
            self.recover()
            raise
