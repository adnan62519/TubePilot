import sys, time, threading, queue, csv
import engine as e
import monitor
from datetime import datetime
import display
from display import px
from PIL import Image, ImageDraw, ImageTk
display.enable()
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from widgets import Action, Panel, icon, rounded
from tkinter import font
SEMI='Segoe UI Semibold'

WHITE="#ffffff"
SIDE="#101010"
MUTED="#c6c6c6"

def palette(mode):
    global BG,CARD,TEXT,DIM,HOVER,LINE,SOFT
    if mode=="Dark":
        BG,CARD,TEXT,DIM,HOVER,LINE,SOFT=("#161616","#202020","#fafafa","#b6b6b6","#d2d2d2","#363636","#303030")
    else:
        BG,CARD,TEXT,DIM,HOVER,LINE,SOFT=("#f7f7f7",WHITE,"#161616","#616161","#393939","#dedede","#efefef")

palette("Light")
FONT="Segoe UI"

def frame(parent,color=None,**kw):
    return tk.Frame(parent,bg=color or BG,**kw)

def label(parent,text,size=10,color=None,bold=False,**kw):
    return tk.Label(parent,text=text,font=(SEMI if bold else FONT,size),
                    bg=parent["bg"],fg=color or TEXT,anchor="w",bd=0,**kw)

def button(parent,text,cmd,primary=False,symbol=None):
    return Action(parent,text,cmd,TEXT if primary else CARD,CARD if primary else TEXT,
                  HOVER if primary else SOFT,symbol,None if primary else LINE)

def ellipsis(widget,value):
    face=font.Font(root=widget,font=widget["font"])
    def fit(event):
        n=event.width-px(4)
        if face.measure(value)<=n:
            widget.config(text=value)
            return
        lo,hi=0,len(value)
        while lo<hi:
            mid=(lo+hi+1)//2
            if face.measure(value[:mid]+"…")<=n: lo=mid
            else: hi=mid-1
        widget.config(text=value[:lo]+"…")
    widget.bind("<Configure>",fit)

def textbox(parent,text="",size=11):
    scroll=ttk.Scrollbar(parent,orient="vertical")
    scroll.pack(side="right",fill="y")
    box=tk.Text(parent,bg=CARD,fg=TEXT,wrap="word",font=(FONT,size),relief="flat",
                padx=px(20),pady=px(16),spacing3=px(5),width=1,height=2,selectbackground=TEXT,selectforeground=BG)
    scroll.config(command=box.yview)
    box.config(yscrollcommand=scroll.set)
    box.pack(fill="both",expand=True)
    box.insert("end",text)
    box.config(state="disabled")
    return box

def stamp(t):
    return datetime.fromtimestamp(t).strftime("%d %b  %H:%M") if t else "Pending"

def short_value(n):
    for d,unit in ((1e9,"B"),(1e6,"M"),(1e3,"K")):
        if abs(n)>=d:
            return f"{n/d:.2f}".rstrip("0").rstrip(".")+unit
    return str(int(n))

def chart(c,rows,key,tint,full=False):
    def draw(ev):
        c.redraw=None
        c.delete("all")
        w,h=ev.width,ev.height
        if not rows or w<px(16) or h<px(10) or (full and (w<px(100) or h<px(70))):
            return
        vals=[(r["estimatedMinutesWatched"]/60 if key=="hours" else r[key]) if key!="net" else r["subscribersGained"]-r["subscribersLost"] for r in rows]
        left,right,top,bottom=(px(48),w-px(21),px(18),h-px(30)) if full else (px(3),w-px(4),px(4),h-px(3))
        lo,hi=min(0,min(vals)),max(1,max(vals))
        if not full:
            lo=min(vals)
            hi=max(lo+1,max(vals))
        if full:
            import math
            step=(hi-lo)/4
            unit=10**math.floor(math.log10(step))
            step=next(k*unit for k in [1,1.25,1.5,2,2.5,3,4,5,6,7.5,8,10] if k*unit>=step)
            step=max(1,math.ceil(step))
            lo=math.floor(lo/step)*step
            hi=math.ceil(hi/step)*step
            count=round((hi-lo)/step)
            for i in range(count+1):
                y=top+(bottom-top)*i/count
                c.create_line(left,y,right,y,fill=LINE,dash=(px(3),px(3)))
                c.create_text(left-px(10),y,text=short_value(hi-step*i),fill=DIM,anchor="e",font=(FONT,9))
        pts=[]
        for i,v in enumerate(vals):
            x=left+(right-left)*i/max(len(vals)-1,1)
            y=bottom-(bottom-top)*(v-lo)/(hi-lo)
            pts.extend((x,y))
            if full and i in {round(j*(len(vals)-1)/max(1,min(len(vals)-1,5))) for j in range(6)}:
                c.create_text(x,bottom+px(16),text=e.date.fromisoformat(rows[i]["day"]).strftime("%d %b"),fill=DIM,font=(FONT,9))
        # Supersample only the graph. Keep labels and tooltips at native DPI.
        factor=3 if w*h<1400000 else 2
        surface=Image.new("RGBA",(w*factor,h*factor))
        pen=ImageDraw.Draw(surface)
        coords=[(round(x*factor),round(y*factor)) for x,y in zip(pts[::2],pts[1::2])]
        if len(coords)>1:
            shape=Image.new("L",surface.size,0)
            ImageDraw.Draw(shape).polygon([(left*factor,bottom*factor),*coords,(coords[-1][0],bottom*factor)],fill=255)
            fade=Image.new("L",(1,h))
            fade.putdata([round(46*(1-y/h)**1.3) for y in range(h)])
            surface.paste(tint,(0,0,*surface.size),shape)
            import PIL.ImageChops
            surface.putalpha(PIL.ImageChops.multiply(shape,fade.resize(surface.size)))

            pen.line(coords,fill=tint,width=max(2,round((2.15 if full else 1.65)*display.scale*factor)),joint="curve")
        if full or len(coords)==1:
            radius=round(3.2*display.scale*factor)
            for x,y in coords[-1:]:
                pen.ellipse((x-radius,y-radius,x+radius,y+radius),fill=tint,outline=CARD,width=round(display.scale*factor))
        c.surface=ImageTk.PhotoImage(surface.resize((w,h),Image.Resampling.LANCZOS),master=c)
        c.create_image(0,0,image=c.surface,anchor="nw")
        if full:
            def hover(event):
                i=min(range(len(vals)),key=lambda i:abs(pts[i*2]-event.x))
                c.delete("tip")
                point=pts[2*i]
                c.create_line(point,top,point,bottom,fill=DIM,dash=(3,3),tags="tip")
                r=px(4)
                c.create_oval(point-r,pts[i*2+1]-r,point+r,pts[i*2+1]+r,fill=TEXT,outline=CARD,tags="tip")
                x=max(px(90),min(w-px(90),point))
                c.create_rectangle(x-px(86),0,x+px(86),px(24),fill=TEXT,outline="",tags="tip")
                c.create_text(x,px(12),text=rows[i]["day"]+"   •   "+(f"{vals[i]:,.1f} h" if key=="hours" else f"{vals[i]:,}"),fill=CARD,tags="tip")
            c.bind("<Motion>",hover)
            c.bind("<Leave>",lambda _:c.delete("tip"))
    def schedule(event):
        if getattr(c,"redraw",None):
            c.after_cancel(c.redraw)
        c.redraw=c.after(35,lambda:draw(event))
    c.bind("<Configure>",schedule)
    def cancel(event):
        if getattr(c,"redraw",None):
            c.after_cancel(c.redraw)
    c.bind("<Destroy>",cancel)

class App(tk.Tk):
    pages=["Overview","Daily brief","Videos","Activity","AI coach","Settings","First 24 hours"]
    def __init__(self):
        super().__init__()
        self.title("Tube Pilot 2   /   YouTube analytics")
        self.withdraw()
        display.setup(self,display.dpi(self))
        self.geometry(f"{min(px(1230),self.winfo_screenwidth()-px(45))}x{min(px(835),self.winfo_screenheight()-px(85))}+{px(12)}+{px(6)}")
        self.minsize(px(930),px(610))
        self.mode=e.get("appearance","Light")
        self.apply_style()
        self.jobs=queue.Queue()
        self.busy=""
        self.metric=0
        self.range=28
        self.page=0
        self.answer=""
        self.protocol("WM_DELETE_WINDOW",self.close)
        self.render()
        self.deiconify()
        self.bind("<Configure>",self.check_dpi,add="+")
        for i in range(len(self.pages)):
            self.bind(f"<Control-Key-{i+1}>",lambda ev,k=i:self.render(k))
        self.poll_timer=self.after(200,self.poll)
        self.refresh_timer=self.after(500,self.refresh)
        if e.prefs()["background"] and e.get("auth"):
            monitor.start()

    def apply_style(self):
        palette(self.mode)
        self.config(bg=BG)
        style=ttk.Style(self)
        style.theme_use("clam")
        style.configure("Vertical.TScrollbar",background=LINE,troughcolor=CARD,arrowcolor=DIM,arrowsize=px(10))
        style.configure("TEntry",padding=px(4))
        style.configure("TCombobox",arrowsize=px(13))
        style.configure(".",background=BG,foreground=TEXT,bordercolor=LINE,
                        darkcolor=LINE,lightcolor=BG,focuscolor=TEXT,
                        selectbackground=TEXT,selectforeground=BG)
        for name in ("TCombobox","TEntry"):
            style.configure(name,font=(FONT,10),fieldbackground=BG,arrowcolor=TEXT,padding=px(4))
            style.map(name,fieldbackground=[("readonly",BG)],foreground=[("readonly",TEXT)],
                      background=[("active",LINE),("!disabled",SOFT)],
                      bordercolor=[("focus",TEXT)],lightcolor=[("focus",TEXT)],
                      darkcolor=[("focus",TEXT)],selectbackground=[("focus",TEXT),("!focus",BG)],
                      selectforeground=[("focus",BG),("!focus",TEXT)])
        self.option_add("*Listbox.selectBackground",TEXT)
        self.option_add("*Listbox.selectForeground",BG)
        self.option_add("*Listbox.background",CARD)
        self.option_add("*Listbox.foreground",TEXT)

    def check_dpi(self,event):
        if event.widget is self and not getattr(self,"dpi_pending",False) and display.dpi(self)!=self.resolution:
            self.dpi_pending=True
            self.dpi_timer=self.after(100,self.rescale)

    def rescale(self):
        resolution=display.dpi(self)
        if resolution!=self.resolution:
            display.setup(self,resolution)
            self.minsize(px(930),px(610))
            self.switch(self.mode,refresh=True)
        self.dpi_pending=False

    def switch(self,mode,refresh=False):
        if self.mode==mode and not refresh:
            return
        draft=self.question.get() if self.page==4 else None
        edits={k:v.get() for k,v in self.edits.items()} if self.page==5 else {}
        report=self.report_day.get() if self.page==1 else None
        if not refresh:
            e.put(appearance=mode)
        self.mode=mode
        self.apply_style()
        self.render()
        if draft:
            self.question.insert(0,draft)
        for key,value in edits.items():
            self.edits[key].set(value)
        if report:
            self.report_day.set(report)
            self.report_day.event_generate("<<ComboboxSelected>>")

    def destroy(self):
        for name in ("poll_timer","refresh_timer","dpi_timer"):
            timer=getattr(self,name,None)
            if timer:
                self.after_cancel(timer)
        super().destroy()

    def close(self):
        if self.busy and not messagebox.askyesno("Still working","Cancel the current task and close?"):
            return
        self.destroy()

    def job(self,name,fn):
        if self.busy:
            return
        self.busy=name
        self.status.config(text=name,fg=WHITE)
        def work():
            try:
                self.jobs.put((True,fn()))
            except Exception as err:
                self.jobs.put((False,e.safe_error(err)))
        threading.Thread(target=work,daemon=True).start()

    def poll(self):
        if not self.jobs.empty():
            ok,msg=self.jobs.get()
            kind=self.busy
            self.busy=""
            if not ok:
                if kind=="Asking Ollama…" and "cloud" not in msg:
                    msg="Local model unavailable. Start Ollama and check the model in Settings."
                messagebox.showerror("Tube Pilot",msg)
            elif kind=="Google sign-in…":
                self.page=0
            elif kind=="Asking Ollama…":
                self.answer=msg
            elif kind=="Disconnecting…":
                if msg=="locked":
                    messagebox.showinfo("Sync running","Nothing was erased. Try again after the current sync.")
                else:
                    self.answer=""
                    self.review_context=""
                    self.review_id=None
                    self.page=0
                    if not msg:
                        messagebox.showwarning("Tube Pilot","Local data was erased, but Google did not confirm that access was revoked. "
                            "Remove the app at myaccount.google.com/connections.")
            if not ok or (self.page in (4,5) and kind=="Syncing…") or (kind=="Asking Ollama…" and self.page!=4):
                self.status.config(text="Demo channel" if not self.channel else "Connected",fg=MUTED)
            else:
                self.render()
        self.poll_timer=self.after(250,self.poll)

    def refresh(self):
        if e.get("auth") and not self.busy and (not e.prefs()["background"] or monitor.checkpoint_due() or time.time()-e.get("heartbeat",0)>180):
            cfg=e.prefs()
            elapsed=time.time()-e.get("attempt",0)
            if monitor.checkpoint_due() or elapsed>=60*cfg["interval"] or (elapsed>=300 and e.due(datetime.now(),cfg,e.get("done"))):
                self.job("Syncing…",monitor.tick)
        if not self.busy and self.page in (0,3,6) and self.updated!=e.get("attempt"):
            self.render()
        self.refresh_timer=self.after(30000,self.refresh)

    def connect(self,renew=False):
        if self.busy:
            return
        path=None if renew else filedialog.askopenfilename(title="Google Desktop OAuth client JSON",filetypes=[("Google client","*.json")])
        if path or renew:
            def action():
                with monitor.lock("sync.lock") as active:
                    if not active: raise RuntimeError("Sync pending")
                    e.login(path)
                monitor.tick(True)
            self.answer=""
            self.job("Google sign-in…",action)

    def disconnect(self):
        if self.busy or not messagebox.askyesno("Disconnect","Stop monitoring, revoke this app's Google access and delete all local channel data and reports?"):
            return
        def action():
            with monitor.lock("sync.lock") as locked:
                if not locked:
                    return "locked"
                monitor.startup(False)
                revoked=e.erase()
                import backups
                backups.path().unlink(missing_ok=True)
                e.put(appearance=self.mode)
                return revoked
        self.job("Disconnecting…",action)

    def render(self,page=None):
        if page is not None:
            if page!=4: self.review_context=""
            self.page=page
        for item in self.winfo_children():
            item.destroy()
        self.channel=e.get("channel")
        self.updated=e.get("attempt")
        self.data=e.get("data",dict(days=[],videos=[])) if self.channel else e.sample()
        self.cfg=e.prefs()
        side=frame(self,SIDE,width=px(206))
        side.pack(side="left",fill="y")
        side.pack_propagate(False)
        logo=tk.Canvas(side,height=px(70),bg=SIDE,highlightthickness=0)
        logo.pack(fill="x")
        logo.create_image(px(40),px(39),image=self.mark)
        logo.create_text(px(73),px(38),text="Tube Pilot",fill=WHITE,font=(FONT,16,"bold"),anchor="w")
        def nav(i):
            active=i==self.page
            b=Action(side,self.pages[i],lambda:self.render(i),"#303030" if active else SIDE,
                     WHITE if active else "#bfbfbf","#393939" if active else "#222222",
                     ["overview","brief","video","activity","spark","settings","clock"][i],
                     "#454545" if active else None,height=35,size=10,align="left",radius=9)
            b.pack(fill="x",padx=px(13),pady=px(2))
        for title,items in [("WORKSPACE",(0,6,1,2,3)),("TOOLS",(4,5))]:
            label(side,title,8,"#969696",True).pack(fill="x",padx=px(25),pady=(px(10),px(5)))
            for i in items: nav(i)
        toggle=Panel(side,"#222222","#343434",4,4,10)
        toggle.pack(side="bottom",fill="x",padx=px(15),pady=(px(14),px(18)))
        for name,symbol in [("Light","sun"),("Dark","moon")]:
            active=self.mode==name
            Action(toggle.inner,name,lambda n=name:self.switch(n),WHITE if active else "#222222",
                   SIDE if active else "#cbcbcb","#eeeeee" if active else "#333333",symbol,
                   height=29,size=9,pad=6,radius=6).pack(side="left",expand=True,fill="x")
        identity=frame(side,SIDE)
        identity.pack(side="bottom",fill="x",padx=px(19))
        name=self.channel["name"] if self.channel else "Studio North"
        avatar=tk.Canvas(identity,bg=SIDE,width=px(36),height=px(36),highlightthickness=0)
        avatar.pack(side="left",padx=(0,px(10)))
        avatar.im=ImageTk.PhotoImage(rounded(px(36),px(36),px(18),"#333333","#494949"),master=self)
        avatar.create_image(0,0,image=avatar.im,anchor="nw")
        avatar.create_text(px(18),px(18),text="".join(w[0] for w in name.split()[:2]).upper(),fill=WHITE,font=(SEMI,10))
        label(identity,name[:15]+("…" if len(name)>15 else ""),10,WHITE,True).pack(fill="x")
        state="Monitoring" if time.time()-e.get("heartbeat",0)<120 else "App open"
        self.status=label(identity,self.busy or (state if self.channel else "Demo channel"),9,MUTED)
        self.status.pack(fill="x")
        frame(side,"#303030",height=1).pack(side="bottom",fill="x",padx=px(18),pady=px(16))
        self.body=frame(self,padx=px(24),pady=px(19))
        self.body.pack(fill="both",expand=True)
        head=frame(self.body)
        head.pack(fill="x",pady=(0,px(16)))
        if self.channel:
            button(head,"Sync now",lambda:self.job("Syncing…",lambda:monitor.tick(True)),True,"sync").pack(side="right")
            label(head,"Last sync  "+stamp(e.get("last")),9,DIM).pack(side="right",padx=px(14))
        else:
            button(head,"Connect channel",self.connect,True,"plus").pack(side="right")
            badge=Panel(head,SOFT,LINE,10,5,12)
            badge.pack(side="right",padx=px(12))
            label(badge.inner,"Demo data",9,DIM,True).pack()
        label(head,["Channel overview",*self.pages[1:]][self.page],19,TEXT,True).pack(fill="x")
        self.sub=label(head,["Channel performance","Your latest results and suggested experiments.",
                       "Top videos by views over the latest seven days.","Channel snapshots and monitoring status.",
                       "Ask questions about the latest daily brief.","Manage monitoring, reports and local AI.","Public uploads   ·   1h, 6h and 24h checkpoints"][self.page],10,DIM)
        self.sub.pack(fill="x",pady=(px(2),0))
        if e.get("backup_error"):
            label(self.body,"Automatic backup pending. Check local storage.",9,DIM).pack(fill="x")
        if e.unreadable:
            label(self.body,"⚠  Some saved data cannot be decrypted by this Windows account. Reconnect your channel to replace it.",10,TEXT,True).pack(fill="x",pady=px(5))
        if e.get("error"):
            label(self.body,"⚠  "+e.get("error"),10,TEXT,True).pack(fill="x",pady=px(5))
        (self.overview,self.report,self.videos,self.activity,self.coach,self.settings,self.reviews)[self.page]()

    def reviews(self):
        import firstday as fd
        items=fd.read() if self.channel else fd.demo()
        if e.get("review_error") and self.channel:
            label(self.body,"Upload check pending  ·  "+e.get("review_error"),9,DIM).pack(fill="x")
        if not items:
            return self.empty("clock","Waiting for a public upload",
                "New public videos are checked at 1, 6 and 24 hours. Keep Tube Pilot running or enable background monitoring. Older totals cannot reconstruct the first day.",
                "Monitoring settings",lambda:self.render(5))
        videos=sorted(items.values(),key=lambda v:v["published"],reverse=True)
        selected=getattr(self,"review_id",None)
        if selected not in items:
            selected=next((v["id"] for v in videos if "24" in v["samples"]),videos[0]["id"])
        self.review_id=selected
        v=items[selected]
        when=lambda t:datetime.fromtimestamp(t).strftime("%d %b  %H:%M")
        bar=frame(self.body)
        bar.pack(fill="x",pady=(0,px(12)))
        def export():
            dest=filedialog.asksaveasfilename(defaultextension=".txt",initialfile="First 24 hours.txt")
            if dest:
                e.Path(dest).write_text((self.channel["name"] if self.channel else "DEMO")+"\n"+fd.report(v,self.cfg),encoding="utf8")
        button(bar,"Export",export,False,"export").pack(side="right",padx=(px(10),0))
        def coach():
            self.answer=""
            self.review_context=fd.report(v,self.cfg)
            self.render(4)
            self.question.insert(0,"What should I test next based on this video?")
        button(bar,"Ask coach",coach,True,"spark").pack(side="right",padx=(px(10),0))
        pick=ttk.Combobox(bar,state="readonly",values=[f'{fd.label(x)}    /    {when(x["published"])}    /    {x["title"]}' for x in videos])
        pick.current(videos.index(v))
        pick.pack(fill="x",expand=True,side="left",ipady=px(3))
        def change(_):
            self.review_id=videos[pick.current()]["id"]
            self.render(6)
        pick.bind("<<ComboboxSelected>>",change)
        strip=frame(self.body)
        strip.pack(fill="x",pady=(0,px(12)))
        for i,hour in enumerate(fd.CHECKS):
            strip.columnconfigure(i,weight=1,uniform="checkpoint")
            r=v["samples"].get(str(hour))
            due=v["published"]+hour*3600
            tile=Panel(strip,CARD,TEXT if hour==24 else LINE,12,10)
            tile.grid(row=0,column=i,sticky="nsew",padx=(0,px(10) if i<2 else 0))
            head=frame(tile.inner,CARD)
            head.pack(fill="x")
            icon(head,"clock",DIM,15).pack(side="left",padx=(0,px(6)))
            caption=f"{hour}h check" if not r else "Checked at "+fd.age_text(r["at"]-v["published"])
            label(head,caption,9,DIM,True).pack(side="left")
            if r:
                value=f'{r["views"]:,} views'
                show=lambda k:str(r[k]) if r[k] is not None else "N/A"
                desc=show("likes")+" likes   ·   "+show("comments")+" comments"
            else:
                missed=hour<24 and time.time()>due+fd.GRACE
                value="Missed" if missed else ("Pending" if time.time()>due else "Scheduled")
                desc=when(due)+"  local"
            label(tile.inner,value,14,TEXT,True).pack(fill="x",pady=px(3))
            label(tile.inner,desc,9,DIM).pack(fill="x")
        card=Panel(self.body,CARD,LINE,16,12)
        card.pack(fill="both",expand=True)
        title=label(card.inner,v["title"],12,TEXT,True)
        title.pack(fill="x")
        ellipsis(title,v["title"])
        label(card.inner,"Published "+when(v["published"])+"   ·   24h target "+when(v["published"]+fd.DAY)+"   ·   Local time",9,DIM).pack(fill="x",pady=(px(2),px(7)))
        frame(card.inner,LINE,height=1).pack(fill="x")
        box=textbox(card.inner,size=10)
        box.config(state="normal",padx=0,pady=px(4))
        box.tag_config("lead",font=(SEMI,11),spacing1=px(7))
        box.tag_config("note",foreground=DIM,spacing3=px(8))
        for head,detail in fd.findings(v,self.cfg):
            box.insert("end",head+"\n","lead")
            box.insert("end",detail+"\n","note")
        if v.get("retention"):
            r=v["retention"]
            box.insert("end",f'Watch ratio at {r["sec"]}s   ·   {r["ratio"]:.1f}%\n',"lead")
            box.insert("end",f'Extra context from {r["start"]} to {r["end"]} PT. Calendar days, not the exact first 24 hours.\n',"note")
        box.insert("end","Counters may update later. Compare similar lengths and check the format in Studio. Suggestions are experiments, not confirmed causes.","note")
        box.config(state="disabled")

    def backup(self,restore=False):
        import backups
        if self.busy: return
        if restore:
            file=filedialog.askopenfilename(initialdir=str(e.ROOT),filetypes=[("Tube Pilot backup","*.tpb")])
        else:
            file=filedialog.asksaveasfilename(initialfile="Tube Pilot.tpb",defaultextension=".tpb")
        if not file:return
        try:
            with monitor.lock("sync.lock") as active:
                if not active:
                    return messagebox.showinfo("Sync running","Try again after the current sync.")
                if restore:backups.restore(file)
                else:backups.save(file)
            messagebox.showinfo("Tube Pilot","Recent reports merged." if restore else "Encrypted backup saved for this Windows account.")
        except Exception:
            messagebox.showerror("Backup","Check the file, Windows user and connected channel, then try again.")


    def overview(self):
        now,prev=e.windows(self.data)
        if not now:
            self.empty("clock","Waiting for analytics","Your channel snapshots are available in Activity.","View activity",lambda:self.render(3))
            return
        begin=e.date.fromisoformat(now[0]["day"])
        finish=e.date.fromisoformat(now[-1]["day"])
        self.sub.config(text=f"{begin:%d %b} – {finish:%d %b %Y} PT   ·   "+("Compared with the previous week" if len(now)==len(prev)==7 else f"{len(now)} days reported this week"))
        strip=frame(self.body)
        strip.pack(fill="x",pady=(0,px(14)))
        keys=["views","hours","net","likes"]
        names=["Views","Watch hours","Net subscribers","Likes"]
        def pick(i):
            self.metric=i
            self.render()
        def clickable(w,i):
            w.config(cursor="hand2")
            w.bind("<Button-1>",lambda ev:pick(i))
            for child in w.winfo_children(): clickable(child,i)
        for i,(v,p) in enumerate(zip(e.totals(now),e.totals(prev))):
            strip.columnconfigure(i,weight=1,uniform="kpi")
            tile=Panel(strip,CARD,TEXT if i==self.metric else LINE,14,12)
            tile.grid(row=0,column=i,sticky="nsew",padx=(0,px(11) if i!=3 else 0))
            tile.configure(takefocus=1)
            tile.bind("<Return>",lambda ev,k=i:pick(k))
            tile.bind("<space>",lambda ev,k=i:pick(k))
            tile.bind("<FocusIn>",lambda ev,w=tile:focus_tile(w,TEXT))
            tile.bind("<FocusOut>",lambda ev,w=tile,k=i:focus_tile(w,TEXT if self.metric==k else LINE))
            card=tile.inner
            top=frame(card,CARD)
            top.pack(fill="x")
            icon(top,["eye","clock","person","like"][i],DIM,16).pack(side="left",padx=(0,px(6)))
            label(top,names[i],10,DIM,True).pack(side="left")
            number=f"{v:,.1f}" if i==1 else f"{v:,}"
            label(card,number,20 if len(number)<10 else 15,TEXT,True).pack(fill="x",pady=(px(4),px(3)))
            delta=100*(v/p-1) if p>0 and len(prev)==len(now)==7 else None
            change="—" if delta is None else ("↗ " if delta>0 else "↘ " if delta<0 else "")+f"{abs(delta):.1f}%"
            label(card,change,9,TEXT,True).pack(side="left")
            c=tk.Canvas(card,bg=CARD,width=px(79),height=px(22),highlightthickness=0)
            c.pack(side="right")
            chart(c,now,keys[i],TEXT)
            clickable(tile,i)
        def focus_tile(tile,color):
            if tile.winfo_exists():
                tile.edge=color
                tile.paint()
        foot=Panel(self.body,CARD,LINE,16,12)
        foot.pack(side="bottom",fill="x",pady=(px(14),0))
        button(foot.inner,"Read brief",lambda:self.render(1),False,"arrow").pack(side="right",padx=(px(12),0))
        emblem=Panel(foot.inner,TEXT,None,9,9,11)
        emblem.pack(side="left",padx=(0,px(13)))
        icon(emblem.inner,"spark",CARD,21).pack()
        notes=e.brief(self.data,self.cfg)[3:]
        note=next((x for x in notes if " -" in x and "Within" not in x),notes[0])
        title,_,advice=note.partition(" • ")
        label(foot.inner,"Daily insight     ·     "+title,10,TEXT,True).pack(fill="x")
        desc=label(foot.inner,advice or "Open the full report for details.",10,DIM,justify="left",wraplength=px(420))
        desc.pack(fill="x",pady=(px(3),0))
        desc.bind("<Configure>",lambda ev:desc.config(wraplength=max(1,ev.width-4)))
        mid=frame(self.body)
        mid.pack(fill="both",expand=True)
        right=Panel(mid,CARD,LINE,15,14)
        right.place(relx=.695,relwidth=.305,relheight=1)
        area=Panel(mid,CARD,LINE,16,14)
        area.place(relwidth=.695,width=-px(14),relheight=1)
        bar=frame(area.inner,CARD)
        bar.pack(fill="x")
        def period(n):
            self.range=n
            self.render()
        group=Panel(bar,SOFT,None,3,3,8)
        group.pack(side="right")
        for n in (7,14,28):
            chosen=n==self.range
            Action(group.inner,f"{n}d",lambda n=n:period(n),CARD if chosen else SOFT,
                   TEXT if chosen else DIM,LINE,edge=LINE if chosen else None,
                   height=25,pad=10,size=9,radius=6).pack(side="left")
        label(bar,names[self.metric]+" trend",12,TEXT,True).pack(side="left")
        c=tk.Canvas(area.inner,bg=CARD,height=px(80),highlightthickness=0)
        c.pack(fill="both",expand=True,pady=(px(8),0))
        rows=self.data["days"]
        start=finish-(self.range-1)*e.DAY
        chart(c,[r for r in rows if r["day"]>=str(start)],keys[self.metric],TEXT,True)
        bar=frame(right.inner,CARD)
        bar.pack(fill="x")
        Action(bar,"View all",lambda:self.render(2),CARD,DIM,SOFT,height=29,pad=6,size=9).pack(side="right")
        label(bar,"Top videos",12,TEXT,True).pack(side="left")
        videos=self.data["videos"][:4]
        if not videos:
            label(right.inner,"No videos available",10,DIM).pack(pady=px(20))
        for i,v in enumerate(videos):
            row=frame(right.inner,CARD)
            row.pack(fill="both",expand=True)
            content=frame(row,CARD)
            content.place(relwidth=1,rely=.5,anchor="w")
            line=frame(content,CARD)
            line.pack(fill="x")
            label(line,f'{v["views"]:,}',9,TEXT,True).pack(side="right",padx=(px(6),0))
            title=label(line,v["title"],10,TEXT)
            title.pack(fill="x")
            ellipsis(title,v["title"])
            track=frame(content,SOFT,height=px(4))
            track.pack(fill="x",pady=(px(8),0))
            frame(track,TEXT).place(relwidth=v["views"]/max(1,max(j["views"] for j in videos)),relheight=1)
        label(right.inner,"Views  ·  Last 7 days",9,DIM).pack(fill="x")

    def empty(self,symbol,title,copy,action,cmd):
        card=Panel(self.body,CARD,LINE)
        card.pack(fill="both",expand=True)
        stack=frame(card.inner,CARD)
        stack.place(relx=.5,rely=.48,anchor="center")
        mark=Panel(stack,SOFT,None,14,14,18)
        mark.pack(pady=px(10))
        icon(mark.inner,symbol,TEXT,30).pack()
        label(stack,title,15,TEXT,True).pack()
        label(stack,copy,10,DIM,justify="center",wraplength=px(430)).pack(pady=(px(6),px(18)))
        button(stack,action,cmd,True).pack()


    def report(self):
        card=Panel(self.body,CARD,LINE,20,16)
        card.pack(fill="both",expand=True)
        bar=frame(card.inner,CARD)
        bar.pack(fill="x",pady=(0,px(13)))
        latest="Latest analysis"
        reports={latest:"\n\n".join(e.brief(self.data,self.cfg))}
        reports.update(e.reports())
        icon(bar,"calendar",TEXT,19).pack(side="left",padx=(0,px(9)))
        choose=ttk.Combobox(bar,state="readonly",values=list(reports),width=19)
        self.report_day=choose
        choose.current(0)
        choose.pack(side="left")
        def save():
            path=filedialog.asksaveasfilename(defaultextension=".txt",initialfile="Tube Pilot.txt")
            if path:
                e.Path(path).write_text((self.channel["name"] if self.channel else "DEMO")+"\n"+reports[choose.get()],encoding="utf-8")
        button(bar,"Export text",save,False,"export").pack(side="right")
        frame(card.inner,LINE,height=1).pack(fill="x")
        label(card.inner,"Dates use Pacific time. Test the suggestions before drawing conclusions.",9,DIM).pack(side="bottom",fill="x",pady=(px(10),0))
        box=textbox(card.inner,size=10)
        box.config(padx=px(3),pady=px(8))
        box.tag_config("heading",font=(SEMI,13),spacing1=px(10),spacing3=px(7))
        box.tag_config("lead",font=(SEMI,10),spacing1=px(7))
        box.tag_config("muted",foreground=DIM,spacing3=px(4))
        def change(_=None):
            box.config(state="normal")
            box.delete("1.0","end")
            lines=reports[choose.get()].split("\n\n")
            start=0 if choose.get()==latest else 2
            for i,line in enumerate(lines):
                k=i-start
                if k==3:
                    box.insert("end","Performance vs. the prior week\n","heading")
                if line.startswith("Top subscriber driver"):
                    box.insert("end","Video highlights\n","heading")
                main,sep,detail=line.partition(" • ")
                box.insert("end",main+"\n","heading" if k==0 else "lead" if k>=3 else "muted")
                if sep: box.insert("end",detail+"\n","muted")
            box.config(state="disabled")
        choose.bind("<<ComboboxSelected>>",change)
        change()

    def table(self,parent,cols):
        style=ttk.Style(self)
        style.configure("Treeview",background=CARD,fieldbackground=CARD,foreground=TEXT,
                        rowheight=px(43),font=(FONT,10),borderwidth=0,relief="flat")
        style.configure("Treeview.Heading",background=SOFT,foreground=DIM,font=(SEMI,9),
                        borderwidth=0,padding=px(8),relief="flat")
        style.map("Treeview.Heading",background=[("active",LINE)],foreground=[("active",TEXT)])
        style.map("Treeview",background=[("selected",TEXT)],foreground=[("selected",CARD)])
        tree=ttk.Treeview(parent,columns=cols,show="headings",height=4,selectmode="browse")
        scroll=ttk.Scrollbar(parent,orient="vertical",command=tree.yview)
        def scroll_changed(first,last):
            if float(first)>0 or float(last)<1:
                if not scroll.winfo_manager():
                    scroll.pack(side="right",fill="y",before=tree)
            elif scroll.winfo_manager():
                scroll.pack_forget()
            scroll.set(first,last)
        tree.configure(yscrollcommand=scroll_changed)
        tree.pack(fill="both",expand=True)
        tree.tag_configure("alt",background=BG)
        return tree

    def videos(self):
        videos=self.data["videos"]
        if not videos:
            return self.empty("video","No video data yet","Check your channel activity and try syncing again.","View activity",lambda:self.render(3))
        card=Panel(self.body,CARD,LINE,17,16)
        card.pack(fill="both",expand=True)
        bar=frame(card.inner,CARD)
        bar.pack(fill="x",pady=(0,px(13)))
        label(bar,"Video performance",12,TEXT,True).pack(side="left")
        def export():
            path=filedialog.asksaveasfilename(defaultextension=".csv",initialfile="videos.csv")
            if path:
                with open(path,"w",encoding="utf-8-sig",newline="") as f:
                    w=csv.writer(f)
                    w.writerow(["source"]+cols)
                    for v in ordered:
                        w.writerow(["YouTube" if self.channel else "Demo","'"+v["title"]]+[v[k] for k in cols[1:]])
        button(bar,"Export CSV",export,False,"export").pack(side="right")
        cols=["title","views","estimatedMinutesWatched","averageViewPercentage","subscribersGained"]
        heads=["Video title","Views","Hours","Avg. viewed","Subs gained"]
        detail=Panel(card.inner,SOFT,None,14,13)
        detail.pack(side="bottom",fill="x",pady=(px(12),0))
        name=label(detail.inner,"",11,TEXT,True,justify="left",wraplength=px(570))
        name.pack(fill="x")
        info=label(detail.inner,"",10,DIM)
        info.pack(fill="x",pady=(px(4),0))
        tree=self.table(card.inner,cols)
        ordered=[]
        def show(_=None):
            if not tree.selection(): return
            v=ordered[int(tree.selection()[0])]
            name.config(text=v["title"])
            info.config(text=f'{v["views"]:,} views     ·     {v["estimatedMinutesWatched"]/60:,.1f} watch hours     ·     {v["averageViewPercentage"]:.1f}% viewed     ·     {v["subscribersGained"]:,} new subscribers')
        def sort(k,reverse=True):
            tree.delete(*tree.get_children())
            ordered[:]=sorted(videos,key=lambda v:v[k],reverse=reverse)
            for i,v in enumerate(ordered):
                tree.insert("","end",iid=str(i),tags=("alt",) if i%2 else (),
                            values=["  "+v["title"],f'{v["views"]:,}',f'{v["estimatedMinutesWatched"]/60:.1f}',f'{v["averageViewPercentage"]:.1f}%',v["subscribersGained"]])
            for col,title in zip(cols,heads):
                suffix=("  ↓" if reverse else "  ↑") if col==k else ""
                tree.heading(col,text=title+suffix,anchor="w" if col=="title" else "center",
                             command=lambda c=col:sort(c,not reverse if c==k else c!="title"))
            tree.selection_set("0")
            show()
        for i,col in enumerate(cols):
            tree.column(col,width=px([205,85,85,117,117][i]),stretch=i==0,anchor="w" if i==0 else "center")
        tree.bind("<<TreeviewSelect>>",show)
        sort("views")

    def activity(self):
        if not self.channel:
            return self.empty("activity","Start tracking your channel",
                "Connect your YouTube channel with a Google Desktop OAuth file. Tube Pilot uses read-only access to collect snapshots on this PC.",
                "Connect channel",self.connect)
        ch=self.channel
        strip=frame(self.body)
        strip.pack(fill="x",pady=(0,px(14)))
        for i,(title,value) in enumerate([("Lifetime views",f'{ch["views"]:,}'),("Subscribers (rounded)",f'{ch["subs"]:,}' if ch["subs"] is not None else "Hidden"),("Public uploads",f'{ch["uploads"]:,}')]):
            strip.columnconfigure(i,weight=1,uniform="totals")
            tile=Panel(strip,CARD,LINE)
            tile.grid(row=0,column=i,sticky="nsew",padx=(0,px(12) if i<2 else 0))
            label(tile.inner,title,10,DIM).pack(fill="x")
            label(tile.inner,value,16,TEXT,True).pack(fill="x")
        card=Panel(self.body,CARD,LINE)
        card.pack(fill="both",expand=True)
        label(card.inner,"Snapshot history",12,TEXT,True).pack(fill="x")
        beat=stamp(e.get("heartbeat")) if self.cfg["background"] else "Off"
        label(card.inner,f'Analytics checked  {stamp(self.data.get("fetched"))}     ·     Background monitor  {beat}',9,DIM).pack(fill="x",pady=(px(3),px(12)))
        with e.database() as db:
            rows=db.execute("SELECT * FROM history ORDER BY t DESC LIMIT 200").fetchall()
        tree=self.table(card.inner,["Local time","Lifetime views","Subscribers"])
        for title in tree["columns"]:
            tree.heading(title,text=title,anchor="center")
            tree.column(title,width=px(150),anchor="center")
        for i,(t,v,s) in enumerate(rows):
            tree.insert("","end",values=[stamp(t),f"{v:,}",f"{s:,}" if s is not None else "Hidden"],tags=("alt",) if i%2 else ())

    def coach(self):
        card=Panel(self.body,CARD,LINE,20,18)
        card.pack(fill="both",expand=True)
        bar=Panel(card.inner,SOFT,LINE,10,8,11)
        bar.pack(side="bottom",fill="x",pady=(px(12),0))
        field=tk.Entry(bar.inner,font=(FONT,11),bg=SOFT,fg=TEXT,insertbackground=TEXT,selectbackground=TEXT,selectforeground=BG,relief="flat")
        self.question=field
        field.pack(side="left",fill="x",expand=True,ipady=px(6),padx=px(6))

        def ask():
            q=field.get().strip()
            if not q:
                return
            context=getattr(self,"review_context","") or "\n".join(e.brief(self.data,self.cfg))
            prefix="Demo only" if not self.channel else "YouTube Analytics"
            cfg=self.cfg
            self.job("Asking Ollama…",lambda:q+"\n\n"+e.ask(cfg["model"],cfg["language"],prefix,context,q))
        button(bar.inner,"Ask coach",ask,True,"arrow").pack(side="right")
        field.bind("<Return>",lambda _:ask())
        label(card.inner,"Local Ollama    ·    "+self.cfg["model"]+"    ·    "+self.cfg["language"],9,DIM).pack(side="bottom",pady=(px(9),0))
        if getattr(self,"review_context",""):
            self.sub.config(text="Using the selected video's first-day report.")
        if self.answer:
            textbox(card.inner,self.answer)
        else:
            center=frame(card.inner,CARD)
            center.place(relx=.5,rely=.4,anchor="center")
            mark=Panel(center,TEXT,None,13,13,16)
            mark.pack(pady=px(10))
            icon(mark.inner,"spark",CARD,29).pack()
            label(center,"What would you like to explore?",15,TEXT,True).pack()
            label(center,"Choose a question or type your own below.",10,DIM).pack(pady=(px(6),px(17)))
            def prepare(q):
                field.delete(0,"end")
                field.insert(0,q)
                field.focus_set()
            prompts=["What changed this week?","What should I test next?"] if self.cfg["language"]=="English" else ["Kya behtar hua?","Agli video mein kya test karun?"]
            row=frame(center,CARD)
            row.pack()
            for q in prompts:
                button(row,q,lambda value=q:prepare(value)).pack(side="left",padx=px(4))

    def settings(self):
        actions=frame(self.body)
        actions.pack(side="bottom",fill="x",pady=(px(14),0))
        body=frame(self.body)
        body.pack(fill="both",expand=True)
        settings=Panel(body,CARD,LINE,18,16)
        settings.place(relwidth=.61,width=-px(12),relheight=1)
        right=Panel(body,CARD,LINE,18,16)
        right.place(relx=.61,relwidth=.39,relheight=1)
        box=settings.inner
        label(box,"Report preferences",12,TEXT,True).grid(row=0,column=0,columnspan=2,sticky="w",pady=(0,px(10)))
        box.columnconfigure(1,weight=1)
        fields={}
        for i,(k,title,opts) in enumerate([
            ("interval","Snapshot interval (min)",[15,30,60,120,360]),
            ("hour","Daily brief hour (0–23)",list(range(24))),
            ("threshold","Change alert (%)",[10,15,20,25,30,50]),
            ("language","Advice language",["Roman Urdu","English"]),
            ("model","Ollama model",None)]):
            label(box,title,10,TEXT).grid(row=i+1,column=0,sticky="w",pady=px(10))
            var=tk.StringVar(value=str(self.cfg[k]))
            fields[k]=var
            w=ttk.Combobox(box,textvariable=var,values=opts,state="readonly",width=13) if opts else ttk.Entry(box,textvariable=var,width=13)
            w.grid(row=i+1,column=1,sticky="ew",padx=(px(14),0))
        frame(box,LINE,height=1).grid(row=6,column=0,columnspan=2,sticky="ew",pady=px(13))
        bg=tk.BooleanVar(value=self.cfg["background"])
        notify=tk.BooleanVar(value=self.cfg.get("notify",True))
        for j,(var,caption) in enumerate([(bg,"Run in background and at Windows sign-in"),(notify,"Notify me about daily and 24h reports")]):
            tk.Checkbutton(box,text=caption,variable=var,bg=CARD,fg=TEXT,selectcolor=CARD,
                disabledforeground=DIM,activebackground=CARD,activeforeground=TEXT,font=(FONT,10),
                state="normal" if j or self.channel else "disabled",wraplength=px(310),justify="left",
                cursor="hand2").grid(row=7+j,column=0,columnspan=2,sticky="w",pady=px(5))
        self.edits=dict(fields,background=bg,notify=notify)
        pane=right.inner
        logo=Panel(pane,SOFT,None,10,10,12)
        logo.pack(anchor="w",pady=(0,px(14)))
        icon(logo.inner,"video",TEXT,24).pack()
        label(pane,"YouTube connection",12,TEXT,True).pack(fill="x")
        def paragraph(text):
            item=label(pane,text,10,DIM,wraplength=px(205),justify="left")
            item.pack(fill="x",pady=px(8))
            item.bind("<Configure>",lambda ev:item.config(wraplength=max(1,ev.width-5)))
        if self.channel:
            paragraph("Read-only access. Reconnect keeps this channel’s history.")
            button(pane,"Reconnect",lambda:self.connect(True),True,"sync").pack(anchor="w")
            button(pane,"Use new OAuth file",self.connect).pack(anchor="w",pady=px(5))
            button(pane,"Disconnect & erase",self.disconnect).pack(anchor="w",pady=px(6))
        else:
            paragraph("Enable YouTube Data API v3 and YouTube Analytics API. Select your Google Desktop OAuth JSON file to connect.")
            button(pane,"Connect channel",self.connect,False,"plus").pack(anchor="w",pady=px(6))
        frame(pane,LINE,height=1).pack(fill="x",pady=px(13))
        label(pane,"Monitoring",10,TEXT,True).pack(fill="x")
        paragraph("Keep Windows signed in, awake and online. YouTube Analytics can be delayed.")

        def save():
            cfg={k:int(v.get()) if k in ("interval","hour","threshold") else v.get().strip() for k,v in fields.items()}
            cfg["notify"]=notify.get()
            cfg["background"]=bg.get()
            if not e.local_model(cfg["model"]):
                return messagebox.showerror("Tube Pilot","Enter the name of a downloaded Ollama model, such as qwen2.5:1.5b. "
                    "Cloud models are not allowed because they send your channel data off this PC.")
            if cfg["background"] or self.cfg["background"]:
                monitor.startup(bg.get())
            e.put(settings=cfg)
            if bg.get():
                monitor.start()
            self.render()
            messagebox.showinfo("Tube Pilot","Preferences saved.")
        button(actions,"Save settings",save,True,"check").pack(side="right")
        if self.channel:
            button(actions,"Backup",self.backup,False,"export").pack(side="left")
            button(actions,"Restore",lambda:self.backup(True)).pack(side="left",padx=px(6))
        else:
            label(actions,"Report times use your local clock.",9,DIM).pack(side="left")

if __name__=="__main__":
    if "--smoke" in sys.argv:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            e.ROOT=e.Path(tmp)
            from google_auth_oauthlib.flow import InstalledAppFlow
            import requests
            assert e.ZoneInfo("America/Los_Angeles")
            assert e.protect(e.protect(b"test"),True)==b"test"
            ui=App()
            ui.update()
            hwnd=display.user.GetAncestor(ui.winfo_id(),2)
            assert ui.icons==[display.user.SendMessageW(hwnd,0x7f,k,0) for k in (0,1)]
            assert ui.resolution==display.dpi(ui)
            assert ui.mark.width()==px(42)
            ui.after(150,ui.quit)
            ui.mainloop()
            def charts(widget):
                for child in widget.winfo_children():
                    if isinstance(child,tk.Canvas) and hasattr(child,"surface"):
                        yield child
                    yield from charts(child)
            assert len(list(charts(ui.body)))>=4
            ui.withdraw()
            for mode in ("Dark","Light"):
                ui.switch(mode)
                assert e.get("appearance")==mode
                for page in range(7):
                    ui.render(page)
                    ui.update_idletasks()
            ui.destroy()
    elif "--alert" in sys.argv or "--review-alert" in sys.argv:
        review="--review-alert" in sys.argv
        palette(e.get("appearance","Light"))
        notice=tk.Tk()
        display.setup(notice,display.dpi(notice))
        notice.title("Tube Pilot")
        notice.configure(bg=CARD,padx=px(22),pady=px(18))
        notice.attributes("-topmost",True)
        notice.geometry(f"{px(355)}x{px(125)}+{max(0,notice.winfo_screenwidth()-px(385))}+{max(0,notice.winfo_screenheight()-px(240))}")
        label(notice,"24-hour review ready" if review else "Daily brief ready",14,TEXT,True).pack(fill="x")
        label(notice,"Open Tube Pilot → First 24 hours." if review else "Open Tube Pilot → Daily brief to review.").pack(fill="x",pady=px(6))
        button(notice,"Dismiss",notice.destroy).pack(anchor="e")
        notice.after(45000,notice.destroy)
        notice.mainloop()
    elif "--monitor" in sys.argv:
        monitor.run()
    else:
        with monitor.lock("interface.lock") as ok:
            if ok:
                App().mainloop()
            else:
                messagebox.showinfo("Tube Pilot","Tube Pilot is already open.")

