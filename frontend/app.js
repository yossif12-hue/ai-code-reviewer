const $ = (id) => document.getElementById(id);
const sample = `def calculate_total(items):\n    # TODO: validate input\n    total = 0\n    for item in items:\n        total += eval(item)\n    return total\n\ntry:\n    print(calculate_total(["1 + 2"]))\nexcept:\n    pass\n`;
const codeInput = $("codeInput");
function setCode(value){ codeInput.value=value; updateLines(); }
function updateLines(){ const n=Math.max(1,codeInput.value.split("\n").length); $("lineGutter").textContent=Array.from({length:n},(_,i)=>i+1).join("\n"); $("lineCount").textContent=`${n} سطر`; }
setCode(sample);
codeInput.addEventListener("input", updateLines);
$("sampleBtn").addEventListener("click",()=>setCode(sample));
$("clearBtn").addEventListener("click",()=>{ $("report").classList.add("hidden"); $("emptyState").classList.remove("hidden"); $("serviceStatus").textContent="جاهز للتحليل"; });
$("fileInput").addEventListener("change", async (event)=>{ const file=event.target.files[0]; if(file) setCode(await file.text()); });
$("langToggle").addEventListener("click",()=>{ const rtl=document.documentElement.dir==="rtl"; document.documentElement.dir=rtl?"ltr":"rtl"; $("langToggle").textContent=rtl?"AR":"EN"; });
function escapeHtml(value){return String(value).replace(/[&<>'"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;",'"':"&quot;"}[c]));}
function render(data){
  $("emptyState").classList.add("hidden"); $("report").classList.remove("hidden"); $("score").textContent=data.score; $("summary").textContent=data.summary; $("meta").textContent=`${data.filename} · ${data.lines} سطر · ${data.duration_ms}ms`; $("findingCount").textContent=data.findings.length; $("docScore").textContent=`${data.comment_insights.documentation_score}/100`;
  const categories={syntax:"صياغة",logic:"منطق",security:"أمان",performance:"أداء",quality:"جودة",documentation:"توثيق"}; const counts={}; data.findings.forEach(f=>counts[f.category]=(counts[f.category]||0)+1); $("findingStats").innerHTML=Object.entries(counts).map(([k,v])=>`<div class="stat">${categories[k]||k} <b>${v}</b></div>`).join("")||'<div class="stat">لا توجد ملاحظات <b>✓</b></div>';
  $("findings").innerHTML=data.findings.map(f=>`<article class="finding ${f.severity}"><div class="finding-top"><span class="finding-title">${escapeHtml(f.title)}</span><span class="finding-badge">${escapeHtml(f.severity.toUpperCase())} · L${f.line}</span></div><p>${escapeHtml(f.message)}</p><code>اقتراح: ${escapeHtml(f.suggestion)}</code></article>`).join("")||'<div class="insight-card">الكود اجتاز القواعد الحالية. لا تنسَ تشغيل اختبارات المشروع.</div>';
  const c=data.comment_insights; $("commentInsights").innerHTML=`<b>${c.comments}</b> تعليقات · <b>${c.docstrings}</b> docstrings · <b>${c.todos}</b> TODO · <b>${c.fixmes}</b> FIXME<br>${escapeHtml(c.summary)} · اللغة: ${escapeHtml(c.detected_language)}`;
}
$("analyzeBtn").addEventListener("click",async()=>{ const code=codeInput.value.trim(); if(!code){alert("أدخل كودًا أولًا");return;} const btn=$("analyzeBtn"); btn.disabled=true; $("serviceStatus").textContent="جارٍ تحليل الكود…"; try{ const response=await fetch("/api/analyze",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({code,language:"python",filename:"snippet.py"})}); const data=await response.json(); if(!response.ok) throw new Error(data.detail||"فشل التحليل"); render(data); $("serviceStatus").textContent="اكتمل التحليل"; }catch(error){ $("serviceStatus").textContent="حدث خطأ"; alert(error.message); }finally{btn.disabled=false;} });
