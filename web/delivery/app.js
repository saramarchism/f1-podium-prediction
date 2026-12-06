"use strict";
const $ = id => document.getElementById(id);
const percent = value => value == null ? "No history" : new Intl.NumberFormat("en-GB", {style:"percent", maximumFractionDigits:1}).format(value);
const el = (tag, text, cls) => {const node=document.createElement(tag); if(text!==undefined) node.textContent=text; if(cls) node.className=cls; return node;};
let races=[];
function updateRaces(){
  $("race").replaceChildren();
  races.filter(r=>String(r.year)===$("year").value).forEach(r=>{
    const option=el("option",`${String(r.round).padStart(2,"0")} · ${r.name}`); option.value=r.race_id; $("race").append(option);
  });
}
function showResult(data){
  $("race-title").textContent=`${data.race.year} · ${data.race.name}`;
  $("cutoff").textContent=`Local cutoff: ${data.race.cutoff.replace("T"," ").replace(/\.\d+(?=[+-])/,"").replace(/([+-]\d\d:\d\d)$/, " UTC$1")}`;
  $("cards").replaceChildren();
  data.entrants.filter(r=>r.selected).forEach(r=>{
    const card=el("article",undefined,"card");card.append(el("h3",r.driver),el("div",r.team,"team"),el("div",percent(r.probability),"probability"),el("div","Estimated podium probability","probability-label"));
    const facts=el("div",undefined,"facts");
    facts.append(el("p",`Qualifying: ${r.qualifying_position===null?"no classified position":"P"+r.qualifying_position}`),
      el("p",r.driver_history_count===0?"Driver: no history in the available period.":`Driver: ${percent(r.driver_recent_podium_rate)} podium rate over the last ${r.driver_history_count} recorded race entries (up to 5).`),
      el("p",r.team_history_gp_count===0?"Team: no earlier races this season.":`Team: ${percent(r.team_recent_podium_rate)} podium share per driver, averaged over the last ${r.team_history_gp_count} GP this season (up to 5). The model also uses team podium share across all preceding GP this season, considering both drivers.`));
    const details=el("details");details.append(el("summary","How the score is built"));
    const groups=r.score_explanation.grouped_log_odds;
    details.append(el("p",`Log-odds contributions: qualifying ${groups.qualifying.toFixed(2)}, driver ${groups.driver_form.toFixed(2)}, team ${groups.team_form.toFixed(2)}; intercept ${r.score_explanation.intercept.toFixed(2)}.`),el("p","These describe the model calculation, not causes of the race outcome."));
    facts.append(details);card.append(facts);$("cards").append(card);
  });
  $("entrants").replaceChildren();
  data.entrants.forEach(r=>{
    const row=el("tr",undefined,r.selected?"selected":"");const name=el("td",r.driver);
    if(r.selected)name.append(el("span","Selected by the model","pick-note"));
    const reference=el("td",percent(r.qualifying_reference_probability));
    if(r.qualifying_reference_selected)reference.append(el("span","Selected by the reference","pick-note"));
    row.append(name,el("td",r.team),el("td",r.qualifying_position===null?"Position unavailable":`P${r.qualifying_position}`),el("td",percent(r.probability)),reference);$("entrants").append(row);
  });
  $("warnings").replaceChildren(...data.warnings.map(w=>el("li",w)));
  $("sources").replaceChildren();
  const source=data.entrants.find(r=>r.qualifying_source_url);
  if(source){const a=el("a","FIA qualifying classification");a.href=source.qualifying_source_url;a.target="_blank";a.rel="noopener noreferrer";$("sources").append(a);}
  $("audit").textContent=`Reproducible run record: ${data.audit_log}. Model: ${data.model.version}.`;
  $("result").hidden=false;
}
function clearResult(){$("result").hidden=true;$("status").className="";$("status").textContent="Race selected. Click Predict podium to run the agent.";}
$("year").addEventListener("change",()=>{updateRaces();clearResult();});
$("race").addEventListener("change",clearResult);
$("race-form").addEventListener("submit",async event=>{
  event.preventDefault();$("predict").disabled=true;$("year").disabled=true;$("race").disabled=true;
  $("result").hidden=true;$("status").className="";$("status").textContent="Verifying numerical artifacts and rebuilding the information available at cutoff…";
  try{
    const response=await fetch(`/api/predict?race_id=${encodeURIComponent($("race").value)}`);const data=await response.json();
    if(!response.ok)throw new Error(data.error||"Prediction unavailable.");
    showResult(data);$("status").textContent="Prediction ready. Numerical artifacts and historical features verified; native documents were not rechecked.";
  }catch(error){$("status").className="error";$("status").textContent=error.message;}
  finally{$("predict").disabled=false;$("year").disabled=false;$("race").disabled=false;}
});
(async()=>{
  try{const response=await fetch("/api/races");if(!response.ok)throw new Error("Race list unavailable.");races=await response.json();
    [...new Set(races.map(r=>r.year))].forEach(year=>{const option=el("option",String(year));option.value=year;$("year").append(option);});updateRaces();
    $("year").disabled=false;$("race").disabled=false;$("predict").disabled=false;$("status").textContent="Choose a season and race to run the agent.";
  }catch(error){$("status").className="error";$("status").textContent=error.message;}
})();
