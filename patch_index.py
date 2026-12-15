#!/usr/bin/env python3
"""
Pemakaian:  python3 patch_index.py index.html index_baru.html
Menerapkan semua perbaikan ke index.html asli. Setiap patch dilaporkan OK / GAGAL.
File asli tidak diubah.
"""
import re, sys, subprocess, tempfile, os

src_path = sys.argv[1] if len(sys.argv) > 1 else "index.html"
out_path = sys.argv[2] if len(sys.argv) > 2 else "index_baru.html"
html = open(src_path, encoding="utf-8").read()
report = []

def patch(name, old, new, all_=True):
    global html
    n = html.count(old)
    if n == 0:
        report.append(("GAGAL", name, "teks asli tidak ditemukan"))
        return
    html = html.replace(old, new) if all_ else html.replace(old, new, 1)
    report.append(("OK", name, f"{n}x"))

def patch_re(name, pattern, repl):
    global html
    new, n = re.subn(pattern, lambda m: repl, html, flags=re.S)
    if n == 0:
        report.append(("GAGAL", name, "pola tidak ditemukan"))
        return
    html = new
    report.append(("OK", name, f"{n}x"))

# ---------------------------------------------------------------- helper JS
HELPERS = r'''/* ═══ PATCH HELPERS ═══ */
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});}
function today(){var d=new Date();return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");}
function waPhone(raw){var p=(raw||"").replace(/\D/g,"");if(p.startsWith("0"))p="62"+p.slice(1);else if(p.startsWith("8"))p="62"+p;return p;}
function stable(v){return JSON.stringify(v,function(k,val){
  if(Array.isArray(val)&&val.length===0)return undefined;
  if(val&&typeof val==="object"&&!Array.isArray(val)){
    var o={};Object.keys(val).sort().forEach(function(key){
      var x=val[key];if(x===null||x===undefined)return;
      o[key]=key==="id"?String(x):x;
    });return o;
  }
  return val;
});}
var RT_SCHEMA={
 transactions:{id:"s",name:"s200",amount:"n",type:"s",date:"s",cat:"s100",status:"s50",payStatus:"s50",payRefId:"s",notes:"s1000"},
 guests:{id:"s",name:"s150",group:"s100",rsvp:"s",count:"n",contact:"s200",gender:"s",vip:"b",vipLevel:"s20",sentCount:"n"},
 vendors:{id:"s",name:"s150",cat:"s100",desc:"s500",phone:"s50",email:"s150",cost:"n",ok:"b",notes:"s1000",photo:"s2500000",photoRatio:"s10",link:"s500"},
 seserahan:{id:"s",name:"s150",cat:"s100",party:"s",status:"s50",price:"n",link:"s500"},
 souvenir:{id:"s",name:"s150",status:"s50",cat:"s100",qty:"n",price:"n",link:"s500"},
 documents:{id:"s",name:"s150",status:"s",desc:"s500",notes:"s1000"},
 brismed:{id:"s",name:"s150",group:"s100",rsvp:"s",count:"n",vip:"b",items:"x"},
 brismedItems:{id:"s",name:"s150",cat:"s100",status:"s50",price:"n",link:"s500"},
 persiapan:{id:"s",name:"s150",cat:"s100",party:"s",status:"s50",price:"n",link:"s500"},
 notes:{id:"s",title:"s200",author:"s150",content:"s20000",updatedAt:"n"},
 calcHistory:{id:"s",expr:"s200",result:"s100",time:"n"}
};
var REQ_DEF={
 transactions:{name:"-",type:"out",amount:0},
 guests:{name:"-",group:"Teman Wanita",rsvp:"Menunggu",count:1},
 vendors:{name:"-",cat:"Lain-Lain"},
 seserahan:{name:"-",cat:"Lain-Lain",party:"Pria",status:"Belum Dibeli"},
 souvenir:{name:"-",status:"Belum Dibeli"},
 documents:{name:"-",status:"Belum Diurus"},
 brismed:{name:"-",group:"Teman Wanita",rsvp:"Menunggu",count:1},
 brismedItems:{name:"-",cat:"Lain-Lain",status:"Belum Dibeli"},
 persiapan:{name:"-",cat:"Lain-Lain",party:"Umum",status:"Belum Dibeli"},
 notes:{title:"Tanpa Judul"},
 calcHistory:{expr:"",result:"0"}
};
function rtClean(col,it){
  var sc=RT_SCHEMA[col];if(!sc)return it;
  var out={};
  for(var k in sc){
    var v=it[k];if(v===undefined||v===null)continue;
    var t=sc[k];
    if(t==="x"){out[k]=v;continue;}
    if(t[0]==="s"){
      v=String(v);var m=parseInt(t.slice(1),10);
      if(m&&v.length>m){if(k==="photo")continue;v=v.slice(0,m);}
    }else if(t==="n"){v=Number(v);if(!isFinite(v)||v<0)v=0;}
    else v=!!v;
    out[k]=v;
  }
  out.id=String(it.id);
  var def=REQ_DEF[col]||{};
  for(var d in def){if(out[d]===undefined||((d==="name"||d==="title")&&out[d]===""))out[d]=def[d];}
  if(col==="transactions"&&!out.date)out.date=today();
  if((col==="guests"||col==="brismed")&&out.count<1)out.count=1;
  return out;
}
function normCol(col,items){
  if(col==="transactions")items.sort(function(a,b){return Number(b.id)-Number(a.id);});
  if(col==="vendors")items=items.map(function(v){return Object.assign({desc:"",phone:"",email:"",notes:"",link:"",photo:null,photoRatio:"16:9",cost:0,ok:false},v);});
  return items;
}
function dropOrphanPays(prefix,id){
  var ref=prefix+id,before=S.transactions.length;
  S.transactions=S.transactions.filter(function(t){return !(t.type==="pay"&&t.payRefId===ref);});
  if(S.transactions.length!==before){markLocalWrite("transactions","_all");fbDelete("transactions");}
}
/* ═══ END PATCH HELPERS ═══ */
'''

WRAP = r'''/* --- save hooks (generik) --- */
  function wrapSave(name,cols){
    var orig=window[name];
    window[name]=function(){
      cols.forEach(function(c){markLocalWrite(c,"_all");});
      orig.apply(this,arguments);
      /* validasi gagal = modal masih terbuka -> jangan sync */
      if(document.getElementById("modal-overlay").classList.contains("open"))return;
      cols.forEach(function(c){fbSave(c);});
    };
  }
  wrapSave("saveTx",["transactions"]);
  wrapSave("saveSes",["seserahan"]);
  wrapSave("saveSouvenir",["souvenir"]);
  wrapSave("saveGuest",["guests"]);
  wrapSave("saveDoc",["documents"]);
  wrapSave("saveVendor",["vendors"]);
  wrapSave("saveBrismed",["brismed"]);
  wrapSave("saveBrismedItem",["brismed","brismedItems"]);
  wrapSave("saveBrismedSeserahan",["brismedItems"]);
  wrapSave("savePersiapan",["persiapan"]);
  '''

# ---------------------------------------------------------------- PATCHES
# 1. helper + sanitasi sebelum menulis ke RTDB
patch("Sisipkan helper", "async function fbSave(col,item){", HELPERS + "async function fbSave(col,item){", all_=False)
patch("fbSave/fbDelete: rtClean",
      "const arr=(S[stateKey(col)]||[]).map(it=>({...it,id:String(it.id)}));",
      "const arr=(S[stateKey(col)]||[]).map(it=>rtClean(col,it));")

# 2. hook save generik (perbaikan TypeError S.vendors[-1].id dll)
patch_re("Hook save generik",
         r"/\* --- saveTx --- \*/.*?(?=/\* --- requestPushPermission)", WRAP)

# 3. urutan + default field saat load/listener
patch("normCol (load & listener)",
      'if(col==="transactions")items.sort((a,b)=>String(b.id).localeCompare(String(a.id)));',
      "items=normCol(col,items);")

# 4. listener: perbandingan stabil
patch("Listener: stable compare", "const localStr=JSON.stringify(S[sk]);", "const localStr=stable(S[sk]);")
patch("Listener: stable remote", "const remoteStr=JSON.stringify(items);", "const remoteStr=stable(items);")
patch("Listener: stable prev/it", "}else if(JSON.stringify(prev)!==JSON.stringify(it)){", "}else if(stable(prev)!==stable(it)){")
patch("Listener: stable calcHistory local", "const localHistStr=JSON.stringify(S.calcHistory||[]);", "const localHistStr=stable(S.calcHistory||[]);")
patch("Listener: stable calcHistory remote", "const remoteHistStr=JSON.stringify(remoteHist);", "const remoteHistStr=stable(remoteHist);")

# 5. vendor
patch("saveVendor: ok mengikuti form", "cost,ok:false,notes,photo,photoRatio,link", "cost,ok:vOk,notes,photo,photoRatio,link")
for fid, ml in [("m-v-name",150),("m-v-desc",500),("m-v-phone",50),("m-v-email",150),("m-v-notes",1000),("m-v-link",500)]:
    patch(f"maxlength {fid}", f'id="{fid}" class="input-field"', f'id="{fid}" maxlength="{ml}" class="input-field"')
patch("Hapus tombol see-all-vendors tersembunyi", '<button id="see-all-vendors" style="display:none"></button>', "", all_=False)

# 6. hapus item -> hapus pembayaran yatim
patch("delItem: hapus pembayaran terkait",
      "if(col)S[col]=S[col].filter(x=>String(x.id)!==String(id));",
      'if(col)S[col]=S[col].filter(x=>String(x.id)!==String(id));'
      'var _pf={ses:"ses_",souvenir:"souv_",vendor:"vnd_",pers:"pers_"}[type];if(_pf)dropOrphanPays(_pf,id);', all_=False)
patch("delItem: perlengkapan bersama",
      "if(S.brismedItems)S.brismedItems=S.brismedItems.filter(x=>String(x.id)!==String(id));",
      'if(S.brismedItems)S.brismedItems=S.brismedItems.filter(x=>String(x.id)!==String(id));dropOrphanPays("brmsi_",id);', all_=False)
patch("delBrismedItem: sync ke RTDB",
      'addNotif("Perlengkapan dihapus","ti-trash");',
      'markLocalWrite("brismed","_all");markLocalWrite("brismedItems","_all");fbSave("brismed");fbSave("brismedItems");addNotif("Perlengkapan dihapus","ti-trash");', all_=False)

# 7. WhatsApp
patch("WA: nomor 08xx -> 62", 'const phone=(g.contact||"").replace(/\\D/g,"");', "const phone=waPhone(g.contact);", all_=False)
patch("WA: link ?to=", 'const fullLink=link+(link.includes("?to=")?"":"")+encodedName;',
      'const base=link.includes("?to=")?link:link+(link.includes("?")?"&to=":"?to=");const fullLink=base+encodedName;', all_=False)
patch("WA: escape textarea", "${msg}</textarea>", "${esc(msg)}</textarea>", all_=False)
patch("WA: escape nama", '<strong style="color:var(--dark)">${g.name}</strong>', '<strong style="color:var(--dark)">${esc(g.name)}</strong>', all_=False)

# 8. status perlengkapan bridesmaid
patch("Status perlengkapan bridesmaid", "/* Pay status pills */",
      'mc.querySelectorAll("[data-brms-st]").forEach(p=>{p.onclick=()=>{brmSesStatus=p.dataset.brmsSt;mc.querySelectorAll("[data-brms-st]").forEach(x=>x.classList.toggle("active",x===p));};});\n  /* Pay status pills */', all_=False)

# 9. edit pembayaran
patch("Edit pembayaran: isi item", "if(!id)txPaySel=null;", 'txPaySel=(ex&&ex.type==="pay")?(ex.payRefId||null):null;', all_=False)

# 10. lain-lain
patch("Riwayat: tx.category -> tx.cat", "tx.category", "tx.cat")
patch("Label tab (id)", 'tabDocs:"Dokumen"', 'tabDocs:"Persiapan"', all_=False)
patch("Label tab (en)", 'tabDocs:"Docs"', 'tabDocs:"Prep"', all_=False)
patch("Mode gelap: jangan timpa tema (1)", "--pink-bg:#2E1820;--pink-card:#281618;--amber-bg", "--amber-bg", all_=False)
patch("Mode gelap: jangan timpa tema (2)", "--rose-light:#3A1828;--teal-light:#0E2018;}", "}", all_=False)
patch("Tanggal lokal (bukan UTC)", 'new Date().toISOString().split("T")[0]', "today()")
patch("CSS transition .18px", "transition:all .18px", "transition:all .18s", all_=False)
patch("CSS 100dvh", ".app{display:flex;flex-direction:column;height:100vh;", ".app{display:flex;flex-direction:column;height:100vh;height:100dvh;", all_=False)
patch("CSS var(--bg)", "background:var(--bg);", "background:var(--cream);")
patch("Anggaran 0 tapi ada pembayaran", "const pct=budget>0?paid/budget:0;", "const pct=budget>0?paid/budget:(paid>0?2:0);", all_=False)
patch("Logout: reload", "if(_fbReady&&_auth){try{await _AU.signOut(_auth);}catch(e){}}",
      "if(_fbReady&&_auth){try{await _AU.signOut(_auth);}catch(e){}}\n  location.reload();return;", all_=False)
patch_re("Foto: jangan simpan tanpa kompresi",
         r'catch\(err\)\{\s*cb\(e\.target\.result\);',
         'catch(err){showToast("⚠️ Gagal memproses foto");')
patch("notifLog: pangkas di RTDB",
      "if(S.notifLog.length>50)S.notifLog=S.notifLog.slice(0,50);",
      'if(S.notifLog.length>50){var _dr=S.notifLog.slice(50);S.notifLog=S.notifLog.slice(0,50);'
      'if(typeof _uid!=="undefined"&&_uid&&_rtdbReady)_dr.forEach(function(d){try{_RD.remove(_RD.ref(_rtdb,rtPath("notifLog/"+String(d.time))));}catch(e){}});}', all_=False)

# 11. escape HTML
patch("Escape: pesan notifikasi", 'line-height:1.4">${n.msg}</div>', 'line-height:1.4">${esc(n.msg)}</div>', all_=False)
patch("Escape: nama vendor", 'font-size:15px">${v.name}</div>', 'font-size:15px">${esc(v.name)}</div>', all_=False)
patch("Escape: deskripsi vendor", 'margin-top:2px">${v.desc}</div>', 'margin-top:2px">${esc(v.desc)}</div>', all_=False)
patch("Escape: nama tamu", 'margin-bottom:4px">${g.name}</div>', 'margin-bottom:4px">${esc(g.name)}</div>', all_=False)
for old, new in [
    ('value="${ex?ex.name:""}"', 'value="${ex?esc(ex.name):""}"'),
    ('value="${ex?ex.desc:""}"', 'value="${ex?esc(ex.desc):""}"'),
    ('value="${ex?ex.phone:""}"', 'value="${ex?esc(ex.phone):""}"'),
    ('value="${ex?ex.email:""}"', 'value="${ex?esc(ex.email):""}"'),
    ('value="${ex?ex.contact:""}"', 'value="${ex?esc(ex.contact):""}"'),
    ('value="${ex&&ex.notes?ex.notes:""}"', 'value="${ex&&ex.notes?esc(ex.notes):""}"'),
    ('value="${ex&&ex.link?ex.link:""}"', 'value="${ex&&ex.link?esc(ex.link):""}"'),
    ('value="${ex&&ex.type!=="pay"?ex.name:""}"', 'value="${ex&&ex.type!=="pay"?esc(ex.name):""}"'),
    ('value="${ex&&ex.type!=="pay"&&ex.notes?ex.notes:""}"', 'value="${ex&&ex.type!=="pay"&&ex.notes?esc(ex.notes):""}"'),
    ('value="${ex&&ex.type==="pay"&&ex.notes?ex.notes:""}"', 'value="${ex&&ex.type==="pay"&&ex.notes?esc(ex.notes):""}"'),
    ('value="${exItem?exItem.name:""}"', 'value="${exItem?esc(exItem.name):""}"'),
    ('value="${exItem&&exItem.link?exItem.link:""}"', 'value="${exItem&&exItem.link?esc(exItem.link):""}"'),
    ('>${ex&&ex.notes?ex.notes:""}</textarea>', '>${ex&&ex.notes?esc(ex.notes):""}</textarea>'),
]:
    patch("Escape form: " + old[:40], old, new)

# ---------------------------------------------------------------- tulis & cek
open(out_path, "w", encoding="utf-8").write(html)
ok = sum(1 for r in report if r[0] == "OK")
for st, name, info in report:
    print(f"[{st:5}] {name} ({info})")
print(f"\n{ok}/{len(report)} patch berhasil -> {out_path}")

m = re.search(r"<script>(.*)</script>", html, flags=re.S)
if m:
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
        f.write(m.group(1)); tmp = f.name
    try:
        r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
        print("Cek sintaks JS:", "OK" if r.returncode == 0 else "ERROR\n" + r.stderr)
    except FileNotFoundError:
        print("Node tidak terpasang, cek sintaks dilewati (buka aplikasi & lihat Console).")
    os.unlink(tmp)
if ok != len(report):
    print("\nPerhatian: ada patch GAGAL. Biasanya karena index.html Anda sudah berbeda dari versi yang saya analisis.")
