"""Tides of the Halifax • interactive Windows title screen and local installer."""
from pathlib import Path
import ctypes, os, queue, sys, threading, traceback
import tkinter as tk
from tkinter import filedialog,messagebox
from PIL import Image,ImageTk
from manager import APP, STOCK, MOD, Manager, steam_game, running, quiet, compile_pack

BASE=Path(__file__).resolve().parent
HOME=Path(os.environ['LOCALAPPDATA'])/APP
SAVES=Path.home()/'AppData/LocalLow/Wombat Brawler/Cast n Chill/Journals'
BG='#0d2630'
FG='#fff1d2'
GOLD='#ffbf79'
SEA='#20434b'
TEXT='#b4d5d2'

def manager(root):
    return Manager(root,HOME,SAVES)

def default_root():
    saved=HOME/'game.txt'
    if saved.is_file():
        p=Path(saved.read_text(encoding='utf8'))
        if (p/'castnchill.exe').is_file():return p
    return steam_game()

class Title:
    def __init__(self,win,preview=False):
        self.win=win
        self.busy=False
        self.preview=preview
        self.root=default_root()
        self.events=queue.Queue()
        win.title(APP+'   •   Unofficial Cast n Chill expansion')
        win.configure(bg=BG)
        win.resizable(False,False)
        win.protocol('WM_DELETE_WINDOW',self.quit)
        win.iconbitmap(str(BASE/'tides.ico'))
        W=min(944,win.winfo_screenwidth()-70,int((win.winfo_screenheight()-254)*16/9))
        H=round(W*9/16)
        win.geometry(f'{W}x{H+158}+{(win.winfo_screenwidth()-W)//2}+{max(10,(win.winfo_screenheight()-H-200)//2)}')
        self.image=ImageTk.PhotoImage(Image.open(BASE/'tides.jpg').resize((W,H),Image.Resampling.LANCZOS))
        self.sky=tk.Canvas(win,width=W,height=H,highlightthickness=0,bg=BG)
        self.sky.pack()
        self.sky.create_image(0,0,anchor='nw',image=self.image)
        self.sky.create_text(20,H-18,text='An unofficial Cast n Chill expansion by Michael Perry',fill=FG,font=('Segoe UI',10,'bold'),anchor='w')
        self.tick=0
        self.shine(W,H)
        self.buttons=[]
        def button(parent,text,action,primary=False,link=False):
            b=tk.Button(parent,text=text,command=action,relief='flat',borderwidth=0,
                        bg=BG if link else GOLD if primary else SEA,
                        fg=TEXT if link else BG if primary else FG,activeforeground=BG,activebackground=FG,
                        cursor='hand2',font=('Segoe UI',10 if link else 12,'normal' if link else 'bold'),
                        padx=9,pady=4 if link else 9,highlightthickness=0)
            b.bind('<Return>',lambda event:b.invoke())
            self.buttons.append(b)
            return b
        bar=tk.Frame(win,bg=BG)
        bar.pack(fill='x',padx=18,pady=(14,0))
        self.play=button(bar,'Play Halifax River',lambda:self.request(MOD,True),True)
        self.play.pack(side='left',fill='x',expand=True,padx=(0,6))
        button(bar,'Play original',lambda:self.request(STOCK,True)).pack(side='left',fill='x',expand=True,padx=(6,0))
        self.info=tk.StringVar()
        tk.Label(win,textvariable=self.info,bg=BG,fg=FG,anchor='w',font=('Segoe UI',10),wraplength=W-36).pack(fill='x',padx=20,pady=(9,2))
        row=tk.Frame(win,bg=BG)
        row.pack(side='bottom',fill='x',padx=10,pady=(0,9))
        button(row,'Game folder',self.choose,link=True).pack(side='left')
        button(row,'Save backups',self.backups,link=True).pack(side='left')
        button(row,'Verify',self.verify,link=True).pack(side='left')
        button(row,'Remove expansion',lambda:self.request(STOCK,False),link=True).pack(side='right')
        self.info.set('Checking your installation…')
        win.after(150,self.refresh)
        win.after(100,self.poll)

    def shine(self,w,h):
        if self.win.state()=='withdrawn':return
        self.sky.delete('light')
        self.tick+=1
        for i in range(9):
            t=(self.tick+5*i)%34
            if t>7:continue
            x=w*(.40+(i*13%21-10)*.009)
            y=h*(.765+(i*7%13)*.012)
            d=min(t,8-t)
            self.sky.create_line(x-d,y,x+d,y,fill='#ffeeb9',width=2,tags='light')
        if self.tick%70<13:
            self.sky.create_oval(.781*w-2,.175*h-2,.781*w+2,.175*h+2,fill='#fffbc4',outline='',tags='light')
        self.win.after(95,self.shine,w,h)

    def quit(self):
        if not self.busy:self.win.destroy()

    def refresh(self):
        try:
            if not self.root:self.info.set('Choose your Cast n Chill game folder to get started.');return
            m=manager(self.root)
            if m.pending.exists():
                self.info.set('Switch interrupted. Choose Verify to recover the previous mode.')
                return
            mode=m.active()
            self.info.set('Cast n Chill is running. Close it before switching modes.' if running() else
                          'Halifax River installed  •  Its six spots are on the lower river of the travel map' if mode==MOD else
                          'Original game active  •  Play Halifax River to install the expansion')
        except Exception as e:self.info.set(str(e))

    def choose(self):
        path=filedialog.askdirectory(title='Select the folder containing castnchill.exe',parent=self.win)
        if path:
            if not (Path(path)/'castnchill.exe').is_file():
                messagebox.showerror(APP,'That folder does not contain castnchill.exe.');return
            self.root=Path(path)
            (HOME/'game.txt').write_text(path,encoding='utf8')
            self.refresh()

    def backups(self):
        folder=HOME/'Backups'
        folder.mkdir(exist_ok=True)
        os.startfile(folder)

    def work(self,fn):
        self.busy=True
        for b in self.buttons:b.configure(state='disabled')
        self.info.set('Checking game files…')
        def worker():
            try:self.events.put(('done',fn()))
            except Exception as e:
                self.events.put(('error',str(e)))
        threading.Thread(target=worker).start()

    def poll(self):
        while not self.events.empty():
            event,msg=self.events.get()
            self.info.set(msg)
            if event!='status':
                self.busy=False
                for b in self.buttons:b.configure(state='normal')
                if event=='error':messagebox.showerror(APP,msg,parent=self.win)
                if event=='done' and msg=='Starting Cast n Chill…':
                    self.win.destroy();return
        self.win.after(100,self.poll)

    def verify(self):
        if not self.root:return self.choose()
        m=manager(self.root)
        if m.pending.exists():
            if messagebox.askyesno(APP,'Recover the game and journals from before the interrupted switch?'):
                self.work(lambda:m.recover() or 'Previous mode restored.')
            return
        self.work(lambda:m.active()+' game files verified.')

    def request(self,target,play):
        if not self.root:return self.choose()
        m=manager(self.root)
        try:
            quiet()
            if m.pending.exists():raise ValueError('Use Verify to recover the previous mode first.')
            active=m.active()
            if active!=target:
                msg=('Install Halifax River and launch?' if target==MOD else
                     'Restore the original game and launch?' if play else 'Remove Halifax River and restore the original game?')
                msg+='\n\nYour current journals will be backed up. Each mode keeps its own progress. Wait for Steam Cloud to finish syncing first.'
                if not messagebox.askyesno(APP,msg,default='no'):return
            elif not play:
                self.info.set('The original game is already active.');return
        except Exception as e:
            messagebox.showerror(APP,str(e));return
        def perform():
            m.switch(target,lambda t:self.events.put(('status',t)))
            if play:
                os.startfile('steam://rungameid/3483740')
                return 'Starting Cast n Chill…'
            return 'Original game restored. Your Halifax saves are still in Save backups.'
        self.work(perform)

def main():
    HOME.mkdir(exist_ok=True)
    if '--check' in sys.argv:
        m=manager(default_root())
        mode=m.active()
        if '--compile' in sys.argv:compile_pack(m.sources())
        (HOME/'check.txt').write_text(mode+' verified')
        (HOME/'failure.txt').unlink(missing_ok=True)
        return 0
    if '--can-uninstall' in sys.argv:
        root=default_root()
        if (HOME/'switch.json').exists():return 1
        return int(bool(root) and manager(root).active()!=STOCK)
    lock=ctypes.windll.kernel32.CreateMutexW(None,False,'Local\\TidesHalifaxManager')
    if not lock or ctypes.windll.kernel32.GetLastError()==183:return 1
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    win=tk.Tk()
    win.tk.call('tk','scaling',1.33333)
    if '--test-ui' in sys.argv:
        win.withdraw()
        title=Title(win,True)
        win.update_idletasks()
        title.refresh()
        (HOME/'ui-check.txt').write_text(title.info.get())
        win.destroy()
        return 0
    Title(win)
    (HOME/'failure.txt').unlink(missing_ok=True)
    win.mainloop()
    return 0

if __name__=='__main__':
    try:sys.exit(main())
    except Exception:
        HOME.mkdir(exist_ok=True)
        (HOME/'failure.txt').write_text(traceback.format_exc())
        if len(sys.argv)==1:messagebox.showerror(APP,'The launcher could not start. See '+str(HOME/'failure.txt'))
        sys.exit(2)
