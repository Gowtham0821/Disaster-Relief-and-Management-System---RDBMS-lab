"""Tkinter interface for the Disaster Relief Supply Management System."""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from disaster_relief.core.database import DatabaseManager

class DisasterReliefGUI:
    def __init__(self, root):
        self.root=root; self.root.title('Disaster Relief Supply Management System'); self.root.geometry('1120x720'); self.root.minsize(900,600)
        self.db=DatabaseManager(); self.user=None
        self.style=ttk.Style(); self.style.theme_use('clam')
        self.style.configure('Treeview',rowheight=27); self.style.configure('Treeview.Heading',font=('Segoe UI',10,'bold'))
        self.show_login()

    def clear(self):
        for w in self.root.winfo_children(): w.destroy()

    def header(self,title,subtitle=''):
        top=ttk.Frame(self.root,padding=(22,16)); top.pack(fill='x')
        ttk.Label(top,text=title,font=('Segoe UI',20,'bold')).pack(anchor='w')
        if subtitle: ttk.Label(top,text=subtitle).pack(anchor='w',pady=(4,0))

    def show_login(self):
        self.clear(); self.header('Disaster Relief Management','Coordinate emergency requests, volunteers and relief supplies.')
        card=ttk.LabelFrame(self.root,text='Sign in',padding=24); card.pack(padx=30,pady=25,fill='x')
        self.login_email=tk.StringVar(); self.login_password=tk.StringVar()
        self.field(card,'Email',self.login_email); self.field(card,'Password',self.login_password,show='*')
        ttk.Button(card,text='Login',command=self.login).pack(anchor='w',pady=12)
        reg=ttk.Frame(self.root,padding=20); reg.pack(fill='x')
        ttk.Label(reg,text='New here?').pack(side='left',padx=(0,12))
        ttk.Button(reg,text='Register as Victim',command=lambda:self.registration('user')).pack(side='left',padx=5)
        ttk.Button(reg,text='Register as Volunteer',command=lambda:self.registration('volunteer')).pack(side='left',padx=5)
        ttk.Separator(self.root).pack(fill='x',padx=25,pady=12)
        ttk.Label(self.root,text='Demo admin: admin@disaster-relief.com  |  Password: admin123',font=('Segoe UI',10,'bold')).pack(anchor='w',padx=30)

    def field(self,parent,label,var,show=None):
        row=ttk.Frame(parent); row.pack(fill='x',pady=6)
        ttk.Label(row,text=label,width=20).pack(side='left')
        e=ttk.Entry(row,textvariable=var,show=show,width=55); e.pack(side='left',fill='x',expand=True)
        return e

    def login(self):
        user=self.db.authenticate_user(self.login_email.get(),self.login_password.get())
        if not user: messagebox.showerror('Login failed','Invalid email or password.'); return
        self.user=user; self.show_dashboard()

    def registration(self,role):
        win=tk.Toplevel(self.root); win.title('Account registration'); win.geometry('520x560'); win.transient(self.root); win.grab_set()
        frm=ttk.Frame(win,padding=22); frm.pack(fill='both',expand=True)
        ttk.Label(frm,text='Victim registration' if role=='user' else 'Volunteer registration',font=('Segoe UI',16,'bold')).pack(anchor='w',pady=(0,15))
        fields={}
        labels=['Username','Email','Password','Location','Contact number']
        if role=='user': labels += ['Emergency type']
        else: labels += ['Skills','Availability']
        for label in labels:
            var=tk.StringVar(); fields[label]=var
            self.field(frm,label,var,show='*' if label=='Password' else None)
        def submit():
            vals={k:v.get().strip() for k,v in fields.items()}
            if not all(vals.values()): messagebox.showerror('Missing details','Please complete every field.',parent=win); return
            ok=self.db.register(role,vals['Username'],vals['Email'],vals['Password'],vals['Location'],vals['Contact number'],
                emergency_type=vals.get('Emergency type',''),skills=vals.get('Skills',''),availability=vals.get('Availability',''))
            if not ok: messagebox.showerror('Registration failed','That username or email is already registered.',parent=win); return
            messagebox.showinfo('Success','Account created. You can now log in.',parent=win); win.destroy()
        ttk.Button(frm,text='Create account',command=submit).pack(anchor='w',pady=18)

    def show_dashboard(self):
        self.clear(); role=self.user['role']; self.header('Welcome, '+self.user['username'],f'Account type: {role.title()}')
        bar=ttk.Frame(self.root,padding=(20,0,20,12)); bar.pack(fill='x')
        ttk.Button(bar,text='Logout',command=self.logout).pack(side='right')
        self.tabs=ttk.Notebook(self.root); self.tabs.pack(fill='both',expand=True,padx=18,pady=8)
        if role=='user': self.user_tabs()
        elif role=='volunteer': self.volunteer_tabs()
        else: self.admin_tabs()

    def make_table(self,parent,columns,headings=None):
        frame=ttk.Frame(parent); frame.pack(fill='both',expand=True,padx=10,pady=10)
        tree=ttk.Treeview(frame,columns=columns,show='headings')
        for col in columns:
            tree.heading(col,text=(headings or {}).get(col,col.replace('_',' ').title())); tree.column(col,width=125,anchor='w')
        y=ttk.Scrollbar(frame,orient='vertical',command=tree.yview); x=ttk.Scrollbar(frame,orient='horizontal',command=tree.xview)
        tree.configure(yscrollcommand=y.set,xscrollcommand=x.set); tree.grid(row=0,column=0,sticky='nsew'); y.grid(row=0,column=1,sticky='ns'); x.grid(row=1,column=0,sticky='ew')
        frame.rowconfigure(0,weight=1); frame.columnconfigure(0,weight=1)
        return tree

    def fill_requests(self,tree,rows):
        tree.delete(*tree.get_children())
        for r in rows: tree.insert('', 'end',iid=str(r['id']),values=(r['id'],r['username'],r['request_type'],r['description'],r['priority'],r['status'],r['location'],r.get('volunteer_name') or '—',r['created_at']))

    def user_tabs(self):
        tab=ttk.Frame(self.tabs); self.tabs.add(tab,text='My Requests')
        actions=ttk.Frame(tab,padding=10); actions.pack(fill='x')
        ttk.Button(actions,text='Submit emergency request',command=self.new_request).pack(side='left')
        self.user_tree=self.make_table(tab,('id','request_type','description','priority','status','location','created_at'))
        self.refresh_user()
    def refresh_user(self):
        rows=self.db.get_user_emergency_requests(self.user['id']); self.user_tree.delete(*self.user_tree.get_children())
        for r in rows:self.user_tree.insert('','end',values=tuple(r[k] for k in ('id','request_type','description','priority','status','location','created_at')))
    def new_request(self):
        win=tk.Toplevel(self.root); win.title('Submit emergency request'); win.geometry('500x480'); win.transient(self.root); win.grab_set()
        f=ttk.Frame(win,padding=20); f.pack(fill='both',expand=True)
        vars={k:tk.StringVar() for k in ['Request type','Priority','Location','Contact']}
        vars['Priority'].set('High')
        for k in ['Request type','Priority','Location','Contact']:
            if k=='Priority':
                row=ttk.Frame(f); row.pack(fill='x',pady=6); ttk.Label(row,text=k,width=18).pack(side='left'); ttk.Combobox(row,textvariable=vars[k],values=['Low','Medium','High','Critical'],state='readonly').pack(side='left',fill='x',expand=True)
            else:self.field(f,k,vars[k])
        ttk.Label(f,text='Description').pack(anchor='w',pady=(8,2)); desc=tk.Text(f,height=6,width=48); desc.pack(fill='both',expand=True)
        def save():
            values=[v.get().strip() for v in vars.values()]; text=desc.get('1.0','end').strip()
            if not all(values) or not text: messagebox.showerror('Missing details','Complete all fields.',parent=win); return
            rid=self.db.create_emergency_request(self.user['id'],vars['Request type'].get(),text,vars['Priority'].get(),vars['Location'].get(),vars['Contact'].get())
            messagebox.showinfo('Submitted',f'Request #{rid} has been submitted.',parent=win); win.destroy(); self.refresh_user()
        ttk.Button(f,text='Submit request',command=save).pack(anchor='w',pady=12)

    def volunteer_tabs(self):
        tab=ttk.Frame(self.tabs); self.tabs.add(tab,text='My Assignments')
        self.vol_tree=self.make_table(tab,('id','username','request_type','description','priority','status','location','created_at'))
        self.refresh_volunteer()
    def refresh_volunteer(self):
        rows=self.db.get_volunteer_assignments(self.user['id']); self.vol_tree.delete(*self.vol_tree.get_children())
        for r in rows:self.vol_tree.insert('','end',values=tuple(r[k] for k in ('id','username','request_type','description','priority','status','location','created_at')))

    def admin_tabs(self):
        requests=ttk.Frame(self.tabs); self.tabs.add(requests,text='Emergency Requests')
        controls=ttk.Frame(requests,padding=8); controls.pack(fill='x')
        ttk.Button(controls,text='Refresh',command=self.refresh_admin_requests).pack(side='left',padx=4)
        ttk.Button(controls,text='Update selected status',command=self.update_status).pack(side='left',padx=4)
        ttk.Button(controls,text='Assign selected to volunteer',command=self.assign_volunteer).pack(side='left',padx=4)
        self.admin_tree=self.make_table(requests,('id','username','request_type','description','priority','status','location','volunteer_name','created_at'))
        self.refresh_admin_requests()
        inv=ttk.Frame(self.tabs); self.tabs.add(inv,text='Inventory')
        actions=ttk.Frame(inv,padding=8); actions.pack(fill='x')
        ttk.Button(actions,text='Add item',command=self.add_inventory).pack(side='left',padx=4)
        ttk.Button(actions,text='Update selected quantity',command=self.update_quantity).pack(side='left',padx=4)
        ttk.Button(actions,text='Refresh',command=self.refresh_inventory).pack(side='left',padx=4)
        self.inv_tree=self.make_table(inv,('id','item_name','category','quantity','unit','location','expiry_date','status'))
        self.refresh_inventory()
        vol=ttk.Frame(self.tabs); self.tabs.add(vol,text='Volunteers')
        self.volunteers_tree=self.make_table(vol,('id','username','email','skills','availability','location','contact_info','status'))
        self.refresh_volunteers()

    def refresh_admin_requests(self): self.fill_requests(self.admin_tree,self.db.get_emergency_requests())
    def selected_id(self,tree):
        sel=tree.selection()
        if not sel: messagebox.showwarning('Select a row','Select a record first.'); return None
        return int(sel[0])
    def update_status(self):
        rid=self.selected_id(self.admin_tree)
        if rid is None:return
        status=simpledialog.askstring('Update status','Enter: Pending, Approved, Assigned, In Progress, Resolved or Rejected',parent=self.root)
        if not status:return
        allowed=['pending','approved','assigned','in progress','resolved','rejected']
        if status.strip().lower() not in allowed: messagebox.showerror('Invalid status','Choose one of the listed statuses.'); return
        self.db.update_request_status(rid,status.strip().title()); self.refresh_admin_requests()
    def assign_volunteer(self):
        rid=self.selected_id(self.admin_tree)
        if rid is None:return
        volunteers=self.db.get_volunteers()
        if not volunteers: messagebox.showinfo('No volunteers','No volunteers have registered yet.'); return
        options='\n'.join(f"{v['id']}: {v['username']} ({v['skills'] or 'No skills listed'})" for v in volunteers)
        vid=simpledialog.askinteger('Assign volunteer','Enter volunteer ID:\n'+options,parent=self.root,minvalue=1)
        if vid is None:return
        if not any(v['id']==vid for v in volunteers):messagebox.showerror('Invalid ID','Volunteer ID not found.');return
        self.db.assign_request_to_volunteer(rid,vid); self.refresh_admin_requests(); messagebox.showinfo('Assigned','Volunteer assigned successfully.')
    def refresh_inventory(self):
        self.inv_tree.delete(*self.inv_tree.get_children())
        for r in self.db.get_inventory():self.inv_tree.insert('','end',iid=str(r['id']),values=tuple(r[k] or '' for k in ('id','item_name','category','quantity','unit','location','expiry_date','status')))
    def add_inventory(self):
        win=tk.Toplevel(self.root); win.title('Add inventory item'); win.geometry('450x430'); win.transient(self.root); win.grab_set()
        f=ttk.Frame(win,padding=20);f.pack(fill='both',expand=True); vs={k:tk.StringVar() for k in ['Item name','Category','Quantity','Unit','Location','Expiry date (YYYY-MM-DD, optional)']}
        for k,v in vs.items():self.field(f,k,v)
        def save():
            try:
                if not all(vs[k].get().strip() for k in ['Item name','Category','Quantity','Unit','Location']):raise ValueError('Complete all required fields.')
                self.db.add_inventory_item(vs['Item name'].get(),vs['Category'].get(),int(vs['Quantity'].get()),vs['Unit'].get(),vs['Location'].get(),vs['Expiry date (YYYY-MM-DD, optional)'].get())
                win.destroy();self.refresh_inventory()
            except ValueError as e:messagebox.showerror('Invalid item',str(e),parent=win)
        ttk.Button(f,text='Save item',command=save).pack(anchor='w',pady=12)
    def update_quantity(self):
        iid=self.selected_id(self.inv_tree)
        if iid is None:return
        q=simpledialog.askinteger('Update quantity','Enter new quantity:',parent=self.root,minvalue=0)
        if q is not None:self.db.update_inventory_quantity(iid,q);self.refresh_inventory()
    def refresh_volunteers(self):
        self.volunteers_tree.delete(*self.volunteers_tree.get_children())
        for r in self.db.get_volunteers():self.volunteers_tree.insert('','end',values=tuple(r[k] or '' for k in ('id','username','email','skills','availability','location','contact_info','status')))
    def logout(self):self.user=None;self.show_login()

def main_gui():
    root=tk.Tk(); DisasterReliefGUI(root); root.mainloop()

if __name__=='__main__': main_gui()
