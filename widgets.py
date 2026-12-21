"""Small native-DPI monochrome controls for Tube Pilot."""
import math
import tkinter as tk
from tkinter import font
from functools import lru_cache
from PIL import Image,ImageDraw,ImageTk
from display import px

@lru_cache(maxsize=160)
def glyph(name,sz,color):
    n=sz*5
    im=Image.new("RGBA",(n,n))
    p=ImageDraw.Draw(im)
    def q(x): return round(x*n/24)
    def pts(items): return tuple(map(q,items))
    weight=q(1.8)
    def line(*args):
        p.line(pts(args),fill=color,width=weight,joint="curve")
        for x,y in (args[:2],args[-2:]):
            dot(x,y,.84)
    def dot(x,y,r):
        p.ellipse(pts((x-r,y-r,x+r,y+r)),fill=color)
    def circle(x,y,r):
        p.ellipse(pts((x-r,y-r,x+r,y+r)),outline=color,width=weight)
    def rect(x,y,u,v,r=2):
        p.rounded_rectangle(pts((x,y,u,v)),q(r),outline=color,width=weight)
    if name=="overview":
        for x,y in [(2,2),(13.5,2),(2,13.5),(13.5,13.5)]: rect(x,y,x+8.5,y+8.5)
    elif name=="brief":
        rect(4,2,20,22)
        for y,w in [(7,8),(12,8),(17,5)]: line(8,y,8+w,y)
    elif name=="video":
        rect(1,4,23,20,4)
        p.polygon(pts((10,8,16.5,12,10,16)),fill=color)
    elif name=="activity":
        line(1.5,12,6,12,9,3,14,21,17.5,12,22.5,12)
    elif name=="spark":
        for x,y,r in [(10,13,9),(19,5,3.5),(19,19,2.5)]:
            for a,b in [(1,1),(-1,1),(-1,-1),(1,-1)]:
                line(x+r*a,y,x+r*.29*a,y+r*.29*b,x,y+r*b)
    elif name=="settings":
        for y,x in [(5,8),(12,16),(19,10)]:
            line(2,y,x-2.5,y)
            circle(x,y,2.5)
            line(x+2.5,y,22,y)
    elif name=="sun":
        circle(12,12,5)
        for i in range(8):
            a=math.pi*i/4
            line(12+8.4*math.cos(a),12+8.4*math.sin(a),12+10.6*math.cos(a),12+10.6*math.sin(a))
    elif name=="moon":
        p.arc(pts((2,2,22,22)),20,265,fill=color,width=weight)
        p.arc(pts((10,-2,27,15.8)),70,210,fill=color,width=weight)
    elif name=="eye":
        line(1,12,4.5,8,8,5.8,12,5,16,5.8,19.5,8,23,12,19.5,16,16,18.2,12,19,8,18.2,4.5,16,1,12)
        circle(12,12,3.6)
    elif name=="clock":
        circle(12,12,10)
        line(12,6,12,12,16,14.5)
    elif name=="person":
        circle(9,7,4.5)
        p.arc(pts((1.5,13,16.5,28)),180,360,fill=color,width=weight)
        line(19,8,19,15)
        line(15.5,11.5,22.5,11.5)
    elif name=="like":
        rect(2,10,6.5,21,1)
        line(6.5,11,10,7,11,2,13,2,14.5,4,14,9,20,9,22,11,20,19,18,21,6.5,21)
    elif name=="link":
        p.arc(pts((2,7,16,21)),40,225,fill=color,width=weight)
        p.arc(pts((8,3,22,17)),220,405,fill=color,width=weight)
        line(8,16,16,8)
    elif name=="plus":
        line(12,4,12,20)
        line(4,12,20,12)
    elif name=="arrow":
        line(3,12,20,12)
        line(14,6,20,12,14,18)
    elif name=="export":
        line(12,2,12,15)
        line(7,10,12,15,17,10)
        line(3,15,3,21,21,21,21,15)
    elif name=="sync":
        p.arc(pts((3,3,21,21)),190,340,fill=color,width=weight)
        p.arc(pts((3,3,21,21)),10,160,fill=color,width=weight)
        line(16,9,21,9,21,4)
        line(8,15,3,15,3,20)
    elif name=="check": line(3,12,9,18,21,5)
    elif name=="calendar":
        rect(2,4,22,22,3)
        line(7,2,7,6)
        line(17,2,17,6)
        line(3,10,21,10)
    return im.resize((sz,sz),Image.Resampling.LANCZOS)

def icon(parent,name,color,size=18):
    image=ImageTk.PhotoImage(glyph(name,px(size),color),master=parent)
    widget=tk.Label(parent,image=image,background=parent["bg"],bd=0,padx=0,pady=0)
    widget.image=image
    return widget

def rounded(w,h,r,fill,edge=None):
    # Supersample a small tile and stretch only its straight edges.
    if not edge and not r: return Image.new("RGBA",(w,h),fill)
    d=min(r,w//2,h//2)
    a=2*d+1
    tile=Image.new("RGBA",(a*4,a*4))
    ImageDraw.Draw(tile).rounded_rectangle((0,0,a*4-1,a*4-1),radius=4*d,
                                            fill=fill,outline=edge,width=4)
    tile=tile.resize((a,a),Image.Resampling.LANCZOS)
    out=Image.new("RGBA",(w,h),fill)
    if edge: ImageDraw.Draw(out).rectangle((0,0,w-1,h-1),outline=edge)
    for i in (0,1):
        for j in (0,1):
            x,y=i*(d+1),j*(d+1)
            out.paste(tile.crop((x,y,x+d,y+d)),(i*(w-d),j*(h-d)))
    return out

class Panel(tk.Frame):
    def __init__(self,parent,fill,edge=None,padx=16,pady=14,radius=13):
        super().__init__(parent,bg=parent["bg"],bd=0)
        self.edge=edge
        self.radius=radius
        self.inner=tk.Frame(self,bg=fill)
        self.inner.pack(fill="both",expand=True,padx=px(padx),pady=px(pady))
        self.back=tk.Label(self,bg=parent["bg"],bd=0,padx=0,pady=0)
        self.back.place(x=0,y=0,relwidth=1,relheight=1)
        self.back.lower()
        self.bind("<Configure>",self.paint)
    def paint(self,event=None):
        w,h=self.winfo_width(),self.winfo_height()
        if min(w,h)<2: return
        self.image=ImageTk.PhotoImage(rounded(w,h,px(self.radius),self.inner["bg"],self.edge),master=self)
        self.back.configure(image=self.image)

class Action(tk.Canvas):
    def __init__(self,parent,text,command,fill,fg,hover,icon_name=None,edge=None,
                 height=35,size=10,pad=14,align="center",radius=8):
        self.face=("Segoe UI Semibold",size)
        self.text=text
        self.ink=fg
        self.fill=fill
        self.hover=hover
        self.edge=edge
        self.radius=radius
        self.align=align
        self.command=command
        self.pad=px(pad)
        self.symbol=ImageTk.PhotoImage(glyph(icon_name,px(18 if align=="left" else 16),fg),master=parent) if icon_name else None
        self.gap=px(30 if align=="left" else 23) if icon_name else 0
        self.measure=font.Font(root=parent,font=self.face).measure(text)
        super().__init__(parent,highlightthickness=0,bg=parent["bg"],bd=0,
                         width=self.measure+self.gap+self.pad*2,height=px(height),
                         takefocus=1,cursor="hand2")
        self.over=False
        self.bind("<Configure>",self.paint)
        self.bind("<Enter>",lambda ev:self.hot(True))
        self.bind("<Leave>",lambda ev:self.hot(False))
        self.bind("<Button-1>",lambda ev:self.paint(pressed=True))
        self.bind("<ButtonRelease-1>",self.release)
        for key in ("<Return>","<space>"):
            self.bind(key,lambda ev:self.command())
        for key in ("<FocusIn>","<FocusOut>"):
            self.bind(key,self.paint)
    def hot(self,state):
        self.over=state
        self.paint()
    def release(self,ev):
        self.paint()
        if 0<=ev.x<self.winfo_width() and 0<=ev.y<self.winfo_height():
            self.command()
    def paint(self,event=None,pressed=False):
        w,h=self.winfo_width(),self.winfo_height()
        if min(w,h)<2: return
        self.delete("all")
        border=self.ink if self.focus_get()==self or pressed else self.edge
        fill=self.hover if self.over else self.fill
        radius=0 if fill==self["bg"] and not border else px(self.radius)
        self.bgimg=ImageTk.PhotoImage(rounded(w,h,radius,fill,border),master=self)
        self.create_image(0,0,image=self.bgimg,anchor="nw")
        x=self.pad if self.align=="left" else (w-self.measure-self.gap)//2
        y=h//2+int(pressed)
        if self.symbol:
            self.create_image(x,y,image=self.symbol,anchor="w")
        self.create_text(x+self.gap,y,text=self.text,font=self.face,fill=self.ink,anchor="w")

