import re
from pathlib import Path
from tkinter import filedialog, messagebox
import tkinter as tk
import customtkinter as ctk

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

SIGNATURE="Asb3Eg/4H81ZSBhwhBJULhU2JQBcH17U7eXaw8RffR1E2wbyiAAlg3cHS9EjjgNNkQmr+r6c/KPiUrR5J3rr10OIye5c/De2Yhojo+P8f1B0lwDgIdRR8S7goUAWCxhlYSC9GMnYQYfMiDFzLfLr1M5n/YIPL7uXls/WgrdMdeXAPDmaw7/KWB+NK1ZH8jfYg6J3FhJc/A5pjpQ4B1uMJMkk1pS+cIrpfxBFXQmDs1G5vZjLT8z31VRcO3dIh8+SAPmXX/MN3fRV36NPzt8xytkGIyTMm7JEVvs2Cm3PTBRgTMFGhcI8I3vXZIOkyiJpVUvyO/jhZ3F+3BdyNkN1+Q=="
SYSTEM_CODE="PMS"; EMPLOYER_ID="00072384   "; EMPLOYER_ACCOUNT="SA3380000510608016271879"
FILE_DATE="20260604"; MAIN_REF="17 - 4071377 18-"; DEFAULT_REF="998764172"; DEFAULT_UNIFIED="12-1007479"
PREFIX="SA4760000789000"

def clean_amount(v):
    v=str(v or "").replace(",","").replace("ريال","").strip()
    m=re.search(r"\d+(?:\.\d+)?",v)
    return float(m.group(0)) if m else 0.0

def amount_dot(v): return f"{int(round(float(v or 0))):013d}.00"
def amount_comma(v): return f"{int(round(float(v or 0))):010d},00"
def make_iban(nid): return PREFIX + re.sub(r"\D","",str(nid))[-7:].zfill(7)

def extract_unified(text):
    m=re.search(r"(\d{1,3})\s*-\s*(\d{5,12})", text)
    return f"{m.group(1)}-{m.group(2)}" if m else ""

def parse_workers(raw, default_salary):
    raw=raw.replace("：",":").replace("\t"," ")
    blocks=re.split(r"(?=\s*(?:الاسم|اسم)\s*:)",raw)
    workers=[]
    for b in blocks:
        b=b.strip()
        if not b or not re.search(r"(?:الاسم|اسم)\s*:",b): continue
        nm=re.search(r"(?:الاسم|اسم)\s*:\s*([^\n\r]+)",b)
        im=re.search(r"(?:رقم\s*الهوية|الهوية|الإقامة|الاقامة)\s*:?\s*(\d{7,15})",b)
        if not im:
            ids=re.findall(r"\b\d{7,15}\b",b)
            if ids:
                class M:
                    def __init__(self,v): self.v=v
                    def group(self,n): return self.v
                im=M(ids[0])
        amounts=[]
        for line in b.splitlines():
            line=line.strip()
            if any(x in line for x in ["إجازة","اجازة","أضافة حساب بنكي","إضافة حساب بنكي","اضافة حساب بنكي","غير مبررة","مؤسسة","شركة"]): continue
            if "الهوية" in line or "الإقامة" in line or "الاقامة" in line: continue
            if re.fullmatch(r"[\d,]+(?:\.\d+)?(?:\s*ريال)?",line):
                val=clean_amount(line)
                if 0 < val < 100000: amounts.append(val)
        empid=im.group(1).strip() if im else ""
        if empid:
            workers.append({"name": nm.group(1).strip() if nm else "Jan","id":empid,"iban":make_iban(empid),"salary":float((amounts[0] if amounts else default_salary) or default_salary or 0)})
    return workers

def validate(ws,u):
    e=[]
    if not u.strip(): e.append("الرقم الموحد مفقود")
    if not ws: e.append("لم يتم استخراج أي عامل")
    for i,w in enumerate(ws,1):
        if not w["id"]: e.append(f"العامل {i}: رقم الهوية مفقود")
        if w["salary"]<=0: e.append(f"العامل {i}: الراتب مفقود")
    return e

def build_file(ws,central,u):
    total=sum(w["salary"] for w in ws)
    lines=["\t".join([SYSTEM_CODE,EMPLOYER_ID,EMPLOYER_ACCOUNT,"SAR",FILE_DATE,amount_dot(total),FILE_DATE,MAIN_REF,"P000  ",u.strip()])]
    try: base=int(central)
    except: base=int(DEFAULT_REF)
    for i,w in enumerate(ws,1):
        lines.append("\t".join([amount_dot(w["salary"]),f"{w['iban']:<37}",f"{'Jan':<142}",f"{'RJHI':<142}",f"Centralization Ref:{base+i-1:<122}","      ",amount_comma(w["salary"]),"0000000000,00","0000000000,00","0000000000,00",w["id"],f"260227515189306{i}","Success ",FILE_DATE]))
    lines+=["-",SIGNATURE]
    return "\n".join(lines)

class App(ctk.CTk):
    def __init__(self):
        super().__init__(); self.title("السيف - فوري"); self.geometry("500x760"); self.configure(fg_color="#171717")
        ctk.CTkLabel(self,text="السيف",font=("Arial",30,"bold"),text_color="#00c8ff").pack(pady=(10,0))
        ctk.CTkLabel(self,text="يلصق النص الخام كامل ويولد ملف فوري",font=("Arial",12),text_color="#eee").pack(pady=(0,8))
        self.e_ref=ctk.CTkEntry(self,width=440,height=34,justify="center"); self.e_ref.insert(0,DEFAULT_REF); self.e_ref.pack(pady=3)
        self.e_salary=ctk.CTkEntry(self,width=440,height=34,justify="center"); self.e_salary.insert(0,"4000"); self.e_salary.pack(pady=3)
        self.e_unified=ctk.CTkEntry(self,width=440,height=34,justify="center"); self.e_unified.insert(0,DEFAULT_UNIFIED); self.e_unified.pack(pady=3)
        ctk.CTkLabel(self,text="اقبل النص الخام: مؤسسة / رقم موحد / إجازة / إضافة حساب بنكي",font=("Arial",11),text_color="#ffd84d").pack(pady=2)
        top=ctk.CTkFrame(self,fg_color="transparent"); top.pack(fill="x",padx=20,pady=5); top.grid_columnconfigure((0,1,2,3,4),weight=1)
        ctk.CTkButton(top,text="لصق",command=self.paste).grid(row=0,column=0,padx=2,sticky="ew")
        ctk.CTkButton(top,text="استخراج الرقم",fg_color="#555",command=self.extract_number).grid(row=0,column=1,padx=2,sticky="ew")
        ctk.CTkButton(top,text="تحديد الكل",fg_color="#555",command=self.select_all).grid(row=0,column=2,padx=2,sticky="ew")
        ctk.CTkButton(top,text="فحص",fg_color="#777",command=self.check).grid(row=0,column=3,padx=2,sticky="ew")
        ctk.CTkButton(top,text="توليد",fg_color="#18c8e8",command=self.generate).grid(row=0,column=4,padx=2,sticky="ew")
        frame=ctk.CTkFrame(self,fg_color="#202020",border_width=1,border_color="#666"); frame.pack(fill="both",expand=True,padx=20,pady=5)
        self.text=tk.Text(frame,bg="#202020",fg="white",insertbackground="white",font=("Arial",12),relief="flat",wrap="word",padx=10,pady=10); self.text.pack(fill="both",expand=True,padx=8,pady=8)
        self.text.bind("<Control-v>",self.paste_event); self.text.bind("<Control-V>",self.paste_event); self.text.bind("<Control-a>",self.select_all_event); self.text.bind("<Control-A>",self.select_all_event)
        bottom=ctk.CTkFrame(self,fg_color="transparent"); bottom.pack(fill="x",padx=20,pady=8); bottom.grid_columnconfigure((0,1),weight=1)
        ctk.CTkButton(bottom,text="حذف",height=38,fg_color="#b0182f",command=lambda:self.text.delete("1.0","end")).grid(row=0,column=0,padx=4,sticky="ew")
        ctk.CTkButton(bottom,text="توليد ملف",height=38,fg_color="#18c8e8",command=self.generate).grid(row=0,column=1,padx=4,sticky="ew")
    def paste_event(self,e=None): self.paste(); return "break"
    def select_all_event(self,e=None): self.select_all(); return "break"
    def paste(self):
        try: self.text.insert("insert",self.clipboard_get())
        except: messagebox.showwarning("تنبيه","لا يوجد نص منسوخ")
    def select_all(self): self.text.tag_add("sel","1.0","end"); self.text.focus_set()
    def extract_number(self):
        u=extract_unified(self.text.get("1.0","end"))
        if u: self.e_unified.delete(0,"end"); self.e_unified.insert(0,u); messagebox.showinfo("تم",f"تم استخراج الرقم الموحد: {u}")
        else: messagebox.showwarning("تنبيه","لم يتم العثور على رقم موحد")
    def workers(self): return parse_workers(self.text.get("1.0","end"),clean_amount(self.e_salary.get()))
    def check(self):
        u=extract_unified(self.text.get("1.0","end"))
        if u: self.e_unified.delete(0,"end"); self.e_unified.insert(0,u)
        ws=self.workers(); errs=validate(ws,self.e_unified.get())
        if errs: messagebox.showerror("نواقص","\n".join(errs[:30]))
        else: messagebox.showinfo("الفحص",f"الفحص سليم\nعدد العمال: {len(ws)}\nالرقم الموحد: {self.e_unified.get()}")
    def generate(self):
        u=extract_unified(self.text.get("1.0","end"))
        if u: self.e_unified.delete(0,"end"); self.e_unified.insert(0,u)
        ws=self.workers(); errs=validate(ws,self.e_unified.get())
        if errs: messagebox.showerror("لا يمكن توليد ملف ناقص","\n".join(errs[:30])); return
        path=filedialog.asksaveasfilename(title="اختار مكان حفظ ملف الأجور",defaultextension=".txt",initialfile=f"{self.e_unified.get().replace('-','')}_fawry.txt",filetypes=[("Text Files","*.txt")])
        if not path: return
        Path(path).write_text(build_file(ws,self.e_ref.get().strip(),self.e_unified.get().strip()),encoding="utf-8")
        messagebox.showinfo("تم",f"تم توليد الملف بنجاح:\n{path}")

if __name__=="__main__":
    App().mainloop()
