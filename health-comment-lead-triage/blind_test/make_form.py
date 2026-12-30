# -*- coding: utf-8 -*-
"""Build a self-contained offline HTML form for the 20-item human blind test.
Truth labels are NOT embedded; model suggestions are shown only in Round B."""
import json
from pathlib import Path
import pandas as pd
BT = Path(__file__).resolve().parent
items = pd.read_csv(BT / "blind_items.csv").to_dict(orient="records")
sug = pd.read_csv(BT / "roundB_model_suggestions.csv")[["blind_id", "model_prob_worthy", "model_label"]]
sugd = {r.blind_id: {"p": float(r.model_prob_worthy), "label": r.model_label} for r in sug.itertuples()}
for it in items:
    it.update(sugd[it["blind_id"]])

HTML = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>评论线索分诊 20 条盲测记录表</title>
<style>
body{font-family:"Microsoft YaHei",sans-serif;background:#f4f6fa;color:#1a2230;margin:0;padding:24px}
.wrap{max-width:860px;margin:0 auto;background:#fff;border-radius:12px;padding:26px 30px;box-shadow:0 4px 18px rgba(20,40,80,.08)}
h1{font-size:22px;margin:0 0 6px;color:#0e3f8c}
.sub{color:#5b6b80;font-size:14px;margin-bottom:16px}
.card{background:#f7f9fc;border:1px solid #d6dce5;border-radius:10px;padding:16px 18px;margin:14px 0}
.meta{color:#5b6b80;font-size:13px;margin-bottom:8px}
.text{font-size:17px;line-height:1.6;white-space:pre-wrap}
button{font-family:inherit;font-size:15px;border:none;border-radius:8px;padding:10px 18px;cursor:pointer}
.primary{background:#1e4fa8;color:#fff}.primary:hover{background:#0e3f8c}
.ghost{background:#e8edf5;color:#1a2230;margin-left:8px}
.row{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}
.hidden{display:none}
.progress{color:#5b6b80;font-size:13px;float:right}
.badge{display:inline-block;background:#fff3cd;color:#7a5c00;border-radius:6px;padding:2px 8px;font-size:13px;margin-left:6px}
.result{font-size:16px;line-height:1.8}
.small{font-size:13px;color:#5b6b80}
.top{display:flex;justify-content:space-between;align-items:center}
</style></head><body><div class="wrap">
<h1>评论线索分诊 · 20 条匿名盲测</h1>
<div class="sub">用途：记录“纯人工独立判断 → 看模型建议后复判”的真实耗时与结果。全程离线运行，不上传任何数据。真值不在页面中。</div>

<div id="s0">
  <div class="card">
    <b>操作步骤</b>
    <ol class="result">
      <li>先填你的姓名（用于凭证），点击“开始第一轮”：逐条只看评论，判断它是否 <b>worthy（值得运营跟进）</b>。页面会自动记录每条耗时。</li>
      <li>20 条判完后进入第二轮：页面会显示同一批评论和你刚才的判断，以及模型给出的 worthy 概率与建议；你可以“维持原判”或“改判”。</li>
      <li>完成后点击“下载记录 CSV”，把文件保存为 <code>blind_test/组员盲测记录_姓名.csv</code> 交给组长汇总。请勿修改导出的时间戳。</li>
    </ol>
    <div class="meta">判定标准一句话：有具体症状/效果反馈、明确咨询、投诉风险、具体表扬 → worthy；纯情绪、玩梗、打卡、广告引流、知识搬运、泛泛而谈 → insufficient。</div>
  </div>
  <label>姓名：<input id="name" style="padding:8px;border:1px solid #c7d4e8;border-radius:6px;width:180px"></label>
  <div class="row"><button class="primary" onclick="startA()">开始第一轮（纯人工判断）</button></div>
</div>

<div id="sA" class="hidden">
  <div class="top"><b>第一轮 · 纯人工独立判断</b><span class="progress" id="pgA"></span></div>
  <div class="card"><div class="meta" id="mA"></div><div class="text" id="tA"></div></div>
  <div class="row">
    <button class="primary" onclick="ansA('worthy')">worthy（值得跟进）</button>
    <button class="ghost" style="margin-left:0" onclick="ansA('insufficient')">insufficient（信息不足）</button>
  </div>
</div>

<div id="sB0" class="hidden">
  <div class="card"><b>第一轮完成。</b><div class="result" id="sumA"></div></div>
  <div class="row"><button class="primary" onclick="startB()">开始第二轮（查看模型建议后复判）</button></div>
</div>

<div id="sB" class="hidden">
  <div class="top"><b>第二轮 · 看模型建议后复判</b><span class="progress" id="pgB"></span></div>
  <div class="card">
    <div class="meta" id="mB"></div>
    <div class="text" id="tB"></div>
    <div class="card" style="background:#fff;border-color:#c7d4e8;margin:12px 0 0" id="sugB"></div>
  </div>
  <div class="row">
    <button class="primary" onclick="ansB(false)">维持我的原判（<span id="keepLbl"></span>）</button>
    <button class="ghost" id="flipBtn" onclick="ansB(true)">改判为另一类</button>
  </div>
</div>

<div id="sDone" class="hidden">
  <div class="card"><b>记录完成，请下载并保存凭证。</b><div class="result" id="sumDone"></div>
  <div class="small">下载的文件包含：姓名、每轮每条判断、每轮及每条的起止时间与耗时、是否改判。请保持原样提交。</div></div>
  <div class="row"><button class="primary" onclick="download()">下载记录 CSV</button></div>
</div>
</div>
<script>
const ITEMS = __ITEMS__;
const now = () => Date.now();
let state = {name:"", A:{}, B:{}, order:[...Array(ITEMS.length).keys()], i:0, bOrder:[...Array(ITEMS.length).keys()], j:0, startedAt:null, roundAStart:null, roundAEnd:null, roundBStart:null, roundBEnd:null};
for (let k=state.order.length-1;k>0;k--){const r=Math.floor(Math.random()*(k+1));[state.order[k],state.order[r]]=[state.order[r],state.order[k]];}
const iso = ts => {const d=new Date(ts);const p=n=>String(n).padStart(2,'0');return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate())+' '+p(d.getHours())+':'+p(d.getMinutes())+':'+p(d.getSeconds());};
function show(id){document.querySelectorAll('.wrap > div').forEach(d=>d.classList.add('hidden'));document.getElementById(id).classList.remove('hidden');}
function startA(){state.name=(document.getElementById('name').value||'').trim(); if(!state.name){alert('请先填写姓名');return;} state.roundAStart=now(); state.roundAEnd=null; state.startedAt=now(); state.i=0; state.A={}; show('sA'); renderA();}
function renderA(){const idx=state.order[state.i]; const it=ITEMS[idx]; document.getElementById('mA').textContent='第 '+(state.i+1)+' / '+ITEMS.length+' 条 · 编号 '+it.blind_id+' · '+it.platform+' · '+it.topic; document.getElementById('tA').textContent=it.text; document.getElementById('pgA').textContent=(state.i+1)+' / '+ITEMS.length; state.A[it.blind_id]={label:null,start:now(),end:null};}
function ansA(label){const idx=state.order[state.i]; const it=ITEMS[idx]; const rec=state.A[it.blind_id]; rec.label=label; rec.end=now(); state.i++; if(state.i<ITEMS.length){renderA();} else {state.roundAEnd=now(); const w=Object.values(state.A).filter(x=>x.label==='worthy').length; document.getElementById('sumA').innerHTML='第一轮共 '+ITEMS.length+' 条，判 worthy <b>'+w+'</b> 条、insufficient <b>'+(ITEMS.length-w)+'</b> 条；总耗时 <b>'+((state.roundAEnd-state.roundAStart)/1000).toFixed(1)+'</b> 秒（平均 '+((state.roundAEnd-state.roundAStart)/1000/ITEMS.length).toFixed(2)+' 秒/条）。'; show('sB0');}}
function startB(){state.roundBStart=now(); state.j=0; state.B={}; show('sB'); renderB();}
function renderB(){const idx=state.order[state.j]; const it=ITEMS[idx]; const prev=state.A[it.blind_id].label; document.getElementById('mB').textContent='第 '+(state.j+1)+' / '+ITEMS.length+' 条 · 编号 '+it.blind_id+' · 你第一轮的判断：'+prev; document.getElementById('tB').textContent=it.text; const pct=(it.p*100).toFixed(1); document.getElementById('sugB').innerHTML='<b>模型建议：</b>P(worthy)=<b>'+pct+'%</b>，倾向 <b>'+it.label+'</b><span class="badge">仅供参考，可改判</span>'; document.getElementById('keepLbl').textContent=prev; document.getElementById('flipBtn').style.display='inline-block'; document.getElementById('pgB').textContent=(state.j+1)+' / '+ITEMS.length; state.B[it.blind_id]={label:null,start:now(),end:null,prev:prev};}
function ansB(flip){const idx=state.order[state.j]; const it=ITEMS[idx]; const prev=state.A[it.blind_id].label; const finalLabel=flip?(prev==='worthy'?'insufficient':'worthy'):prev; const rec=state.B[it.blind_id]; rec.label=finalLabel; rec.end=now(); state.j++; if(state.j<ITEMS.length){renderB();} else {state.roundBEnd=now(); const changed=Object.values(state.B).filter(x=>x.label!==x.prev).length; const acc=Object.values(state.B).filter(x=>x.label===ITEMS.find(t=>t.blind_id===x.blind_id)?.never).length; document.getElementById('sumDone').innerHTML='共 '+ITEMS.length+' 条，第二轮改判 <b>'+changed+'</b> 条；A 轮总耗时 <b>'+((state.roundAEnd-state.roundAStart)/1000).toFixed(1)+'</b> 秒，B 轮总耗时 <b>'+((state.roundBEnd-state.roundBStart)/1000).toFixed(1)+'</b> 秒。'; show('sDone');}}
function csvCell(v){v=String(v==null?'':v); return '"'+v.replace(/"/g,'""')+'"';}
function download(){const rows=[['blind_id','name','platform','text','roundA_label','A_start','A_end','A_seconds','model_prob','model_label','roundB_label','B_start','B_end','B_seconds','changed']];
 for(const it of ITEMS){const a=state.A[it.blind_id], b=state.B[it.blind_id]; rows.push([it.blind_id,state.name,it.platform,it.text,a.label,iso(a.start),iso(a.end),((a.end-a.start)/1000).toFixed(2),it.p,it.label,b.label,iso(b.start),iso(b.end),((b.end-b.start)/1000).toFixed(2),(a.label!==b.label)?1:0]);}
 const csv='\\ufeff'+rows.map(r=>r.map(csvCell).join(',')).join('\\r\\n'); const blob=new Blob([csv],{type:'text/csv;charset=utf-8'});
 const a=document.createElement('a'); a.href=URL.createObjectURL(blob); a.download='blind_test_'+state.name+'.csv'; a.click();
 const meta=[['roundA_start',iso(state.roundAStart)],['roundA_end',iso(state.roundAEnd)],['roundA_seconds',((state.roundAEnd-state.roundAStart)/1000).toFixed(1)],['roundB_start',iso(state.roundBStart)],['roundB_end',iso(state.roundBEnd)],['roundB_seconds',((state.roundBEnd-state.roundBStart)/1000).toFixed(1)]];
 const blob2=new Blob(['\\ufeff'+meta.map(r=>r.map(csvCell).join(',')).join('\\r\\n')],{type:'text/csv;charset=utf-8'}); const a2=document.createElement('a'); a2.href=URL.createObjectURL(blob2); a2.download='blind_test_'+state.name+'_session.csv'; a2.click();}
</script></body></html>"""
html = HTML.replace("__ITEMS__", json.dumps(items, ensure_ascii=False))
(BT / "blind_test_form.html").write_text(html, encoding="utf-8")
print("wrote", BT / "blind_test_form.html", "items", len(items))
