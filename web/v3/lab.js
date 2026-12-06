"use strict";
const $=id=>document.getElementById(id);
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
const pct=n=>n==null?"No history":new Intl.NumberFormat("en-GB",{style:"percent",maximumFractionDigits:1}).format(n);
let ready=false;
function selection(){const [year,round]=$("lab-race").value.split(":").map(Number);return {year,round};}
function message(text,error=false){$("status").textContent=text;$("status").className=error?"error":"";}
function busy(value){$("check-data").disabled=value;$("lab-race").disabled=value;$("forecast").disabled=value||!ready;}
async function request(path,options){const response=await fetch(path,options);const data=await response.json();if(!response.ok)throw new Error(data.error||"Experimental data unavailable.");return data;}
function sources(records){$("sources").replaceChildren();records.forEach(s=>{const p=el("p",undefined,"hint source-url");const a=el("a",s.source_url);a.href=s.source_url;a.target="_blank";a.rel="noopener noreferrer";p.append(a,el("br"),document.createTextNode(`Captured: ${s.retrieved_at} · SHA-256: ${s.sha256}`));$("sources").append(p);});}
$("lab-race").addEventListener("change",()=>{ready=false;$("forecast").disabled=true;$("readiness").hidden=true;$("prediction").hidden=true;$("sources").replaceChildren(el("p","Check this race to inspect its captured sources.","hint"));message("Race selected. Check data availability before forecasting.");});
$("lab-form").addEventListener("submit",async event=>{
  event.preventDefault();busy(true);ready=false;$("forecast").disabled=true;$("prediction").hidden=true;$("readiness").hidden=true;
  message("Checking qualifying and complete preceding-race history. New data remain experimental…");
  try{const r=selection();const data=await request(`/api/experimental/status?year=${r.year}&round=${r.round}`);ready=data.ready;
    $("event-title").textContent=`${data.race.year} · ${data.race.name}`;
    $("window").textContent=`Scheduled start: ${data.scheduled_start} · Qualifying-day deadline from API schedule: ${data.qualifying_day_deadline}`;
    $("checks").replaceChildren(...data.checks.map(c=>{const li=el("li");li.append(el("span",c.passed?"Available":"Waiting / unavailable",`check-state ${c.passed?"ready":"not-ready"}`),document.createTextNode(c.name),el("div",c.detail,"hint"));return li;}));
    $("history").textContent=`Verified historical archive: ${data.verified_prior_gp} GP. New API history for this forecast: ${data.experimental_prior_gp} GP. Historical test-period results are used only as prior information, not for refitting.`;
    sources(data.sources);$("readiness").hidden=false;message(ready?"Experimental inputs are available. This is not a certified FIA-cutoff forecast.":"Forecast unavailable until every readiness check passes. No podium has been invented.");
  }catch(error){ready=false;message(error.message,true);}finally{busy(false);}
});
$("forecast").addEventListener("click",async()=>{
  busy(true);$("prediction").hidden=true;message("Rechecking data and saving the experimental forecast…");
  try{const data=await request("/api/experimental/forecast",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(selection())});
    $("prediction-title").textContent=`${data.race.year} · ${data.race.name}`;$("cards").replaceChildren();
    data.entrants.filter(r=>r.selected).forEach(r=>{const card=el("article",undefined,"card");card.append(el("h3",r.driver),el("div",r.team,"team"),el("div",pct(r.probability),"probability"),el("div","Experimental podium estimate","probability-label"));const facts=el("div",undefined,"facts");facts.append(el("p",`Qualifying: ${r.qualifying_position===null?"Position unavailable":"P"+r.qualifying_position}`),el("p",`Recent driver form: last ${r.driver_history_count} recorded race entries (up to 5) · ${pct(r.driver_recent_podium_rate)} podium rate.`),el("p",`Recent team form: last ${r.team_history_gp_count} GP this season (up to 5). Full-season team form also uses all preceding GP this season, considering both drivers.`));card.append(facts);$("cards").append(card);});
    $("record").textContent=`Saved at ${data.created_at}. Experimental record: ${data.audit_log}.`;
    $("forecast-warnings").replaceChildren(...data.warnings.map(w=>el("li",w)));sources(data.sources);$("prediction").hidden=false;message("Experimental forecast saved. It is separate from the main project results.");
  }catch(error){ready=false;message(error.message,true);}finally{busy(false);}
});
(async()=>{try{const data=await request("/api/experimental/races");$("lab-race").replaceChildren();data.races.forEach(r=>{const o=el("option",`${r.year} · ${r.name}`);o.value=`${r.year}:${r.round}`;$("lab-race").append(o);});if(!data.races.length){message("No upcoming races are available in the public feed. The verified historical section remains available.");return;}$("lab-race").disabled=false;$("check-data").disabled=false;message("Separate experimental mode. Select a race and check data availability.");}catch(error){message(error.message,true);}})();
