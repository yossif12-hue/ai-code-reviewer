const $ = (id) => document.getElementById(id);
const samples = {
  python: `from pathlib import Path\n\ndef read_config(path):\n    # Read a local configuration file for the service\n    return Path(path).read_text()\n\nprint(read_config("config.json"))\n`,
  javascript: `import express from "express";\n\nconst app = express();\n// TODO: replace debug output with structured logging\napp.get("/health", (req, res) => {\n  console.log("health check");\n  res.json({ status: "ok" });\n});\n\napp.listen(3000);\n`,
  typescript: `type User = { id: string; name: string };\n\nexport function findUser(users: User[], id: string) {\n  // Keep the lookup deterministic and easy to test\n  return users.find((user) => user.id === id);\n}\n`,
  java: `public final class UserService {\n    // Fetch one user from the in-memory repository\n    public User findById(List<User> users, String id) {\n        return users.stream().filter(user -> user.id().equals(id)).findFirst().orElse(null);\n    }\n}\n`,
  cpp: `#include <vector>\n#include <string>\n\nstd::string firstName(const std::vector<std::string>& names) {\n    // Return an empty string when no names are available\n    return names.empty() ? "" : names.front();\n}\n`,
  go: `package main\n\nimport "fmt"\n\n// greet keeps the command-line example small and explicit.\nfunc greet(name string) string {\n    return fmt.Sprintf("Hello, %s", name)\n}\n`,
  rust: `fn normalize_name(name: &str) -> String {\n    // Trim user input before storing it\n    name.trim().to_lowercase()\n}\n`,
  php: `<?php\n\n// Render a safe page title from application state\nfunction pageTitle(string $title): string {\n    return htmlspecialchars($title, ENT_QUOTES, "UTF-8");\n}\n`,
  ruby: `class UserPresenter\n  # Keep presentation logic separate from persistence\n  def initialize(user)\n    @user = user\n  end\nend\n`,
  sql: `-- Use a parameterized query in the application layer\nSELECT id, email\nFROM users\nWHERE active = true\nORDER BY created_at DESC;\n`,
  bash: `#!/usr/bin/env bash\nset -euo pipefail\n# Print the configured environment name\nprintf 'Environment: %s\\n' "\${APP_ENV:-development}"\n`
};
const extensions = {python:"py",javascript:"js",typescript:"ts",java:"java",cpp:"cpp",csharp:"cs",go:"go",rust:"rs",php:"php",ruby:"rb",kotlin:"kt",swift:"swift",bash:"sh",sql:"sql"};
const codeInput = $("codeInput");
const languageSelect = $("languageSelect");
function updateLines(){ const n=Math.max(1,codeInput.value.split("\n").length); $("lineGutter").textContent=Array.from({length:n},(_,i)=>i+1).join("\n"); $("lineCount").textContent=`${n} سطر`; }
function setCode(value){ codeInput.value=value; updateLines(); }
function updateLanguage(){ const lang=languageSelect.value; $("editorLanguage").textContent=`${lang} / UTF-8`; setCode(samples[lang] || ""); }
updateLanguage();
codeInput.addEventListener("input", updateLines);
languageSelect.addEventListener("change", updateLanguage);
$("sampleBtn").addEventListener("click",()=>setCode(samples[languageSelect.value] || ""));
$("clearBtn").addEventListener("click",()=>{ $("report").classList.add("hidden"); $("emptyState").classList.remove("hidden"); $("serviceStatus").textContent="جاهز للتحليل"; });
$("fileInput").addEventListener("change", async (event)=>{ const file=event.target.files[0]; if(file){ const extension=file.name.split(".").pop().toLowerCase(); const lang=Object.entries(extensions).find(([,ext])=>ext===extension)?.[0]; if(lang){languageSelect.value=lang; $("editorLanguage").textContent=`${lang} / UTF-8`;} setCode(await file.text()); } });
$("langToggle").addEventListener("click",()=>{ const rtl=document.documentElement.dir==="rtl"; document.documentElement.dir=rtl?"ltr":"rtl"; $("langToggle").textContent=rtl?"AR":"EN"; });
function escapeHtml(value){return String(value).replace(/[&<>'"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;",'"':"&quot;"}[c]));}
function render(data){
  $("emptyState").classList.add("hidden"); $("report").classList.remove("hidden"); $("score").textContent=data.score; $("summary").textContent=data.summary; $("meta").textContent=`${data.filename} · ${data.language} · ${data.lines} سطر · ${data.duration_ms}ms`; $("findingCount").textContent=data.findings.length; $("docScore").textContent=`${data.comment_insights.documentation_score}/100`;
  const categories={syntax:"صياغة",logic:"منطق",security:"أمان",performance:"أداء",quality:"جودة",documentation:"توثيق"}; const counts={}; data.findings.forEach(f=>counts[f.category]=(counts[f.category]||0)+1); $("findingStats").innerHTML=Object.entries(counts).map(([k,v])=>`<div class="stat">${categories[k]||k} <b>${v}</b></div>`).join("")||'<div class="stat">لا توجد ملاحظات <b>✓</b></div>';
  $("findings").innerHTML=data.findings.map(f=>`<article class="finding ${f.severity}"><div class="finding-top"><span class="finding-title">${escapeHtml(f.title)}</span><span class="finding-badge">${escapeHtml(f.severity.toUpperCase())} · L${f.line}</span></div><p>${escapeHtml(f.message)}</p><code>اقتراح: ${escapeHtml(f.suggestion)}</code></article>`).join("")||'<div class="insight-card">الكود اجتاز القواعد الحالية. لا تنسَ تشغيل اختبارات المشروع.</div>';
  const c=data.comment_insights; $("commentInsights").innerHTML=`<b>${c.comments}</b> تعليقات · <b>${c.docstrings}</b> docstrings · <b>${c.todos}</b> TODO · <b>${c.fixmes}</b> FIXME<br>${escapeHtml(c.summary)} · اللغة: ${escapeHtml(c.detected_language)}`;
}
$("analyzeBtn").addEventListener("click",async()=>{ const code=codeInput.value.trim(); if(!code){alert("أدخل كودًا أولًا");return;} const btn=$("analyzeBtn"); btn.disabled=true; $("serviceStatus").textContent="جارٍ تحليل الكود…"; try{ const lang=languageSelect.value; const response=await fetch("/api/analyze",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({code,language:lang,filename:`snippet.${extensions[lang]||"txt"}`})}); const data=await response.json(); if(!response.ok){ const detail=Array.isArray(data.detail)?data.detail.map(d=>d.msg).join("، "):data.detail; throw new Error(detail||"فشل التحليل"); } render(data); $("serviceStatus").textContent="اكتمل التحليل"; }catch(error){ $("serviceStatus").textContent="حدث خطأ"; alert(error.message); }finally{btn.disabled=false;} });
