"use strict";
(() => {
  const node = id => document.getElementById(id);
  const text = (tag, value, cls) => {const element=document.createElement(tag);element.textContent=value;if(cls)element.className=cls;return element;};
  const date = value => new Intl.DateTimeFormat("en-GB", {timeZone:"Europe/Rome",dateStyle:"medium",timeStyle:"medium"}).format(new Date(value))+" (Italy)";
  const percent = value => new Intl.NumberFormat("en-GB",{style:"percent",maximumFractionDigits:1}).format(value);
  let original=null;
  const message=(value,error=false)=>{node("saved-status").textContent=value;node("saved-status").className=error?"error":"";};
  async function request(url,options){const response=await fetch(url,options);const value=await response.json();if(!response.ok)throw new Error(value.error||"Stored trial unavailable.");return value;}
  node("open-saved").addEventListener("click",()=>{
    if(!original)return;
    node("saved-cards").replaceChildren(...original.entrants.filter(row=>row.selected).map(row=>{
      const card=text("article","","card");card.append(text("h3",row.driver),text("div",row.team,"team"),text("div",percent(row.probability),"probability"),text("div","Recorded experimental podium estimate","probability-label"),text("p",`Qualifying P${row.qualifying_position} · Recent driver form: last ${row.driver_history_count} recorded race entries (up to 5). · Recent team form: last ${row.team_history_gp_count} GP this season (up to 5). · Full-season team form: all ${row.numeric_features.team_season_gp_count} preceding GP this season, using both drivers.`));return card;
    }));
    node("saved-record").textContent=`Original run: ${original.run_id}. Issued ${date(original.created_at)}. Opening this record does not change its timestamp.`;
    node("saved-warnings").replaceChildren(...original.warnings.map(value=>text("li",value)));
    node("saved-prediction").hidden=false;message("Original FIA-assisted forecast opened. No new forecast was issued.");
  });
  node("verify-saved").addEventListener("click",async()=>{
    node("verify-saved").disabled=true;message("Rebuilding the recorded inputs and verifying the fixed-model calculation offline…");
    try{const result=await request("/api/experimental/verify-trial",{method:"POST"});
      message(`Verification passed: ${result.feature_values_checked} feature values and all ${result.entrants_checked} probabilities/selections match. No model fitting or new forecast. Checked ${date(result.verified_at)}.`);
    }catch(error){message(error.message,true);}finally{node("verify-saved").disabled=false;}
  });
  (async()=>{try{const result=await request("/api/experimental/saved-trial");original=result.record;
    node("saved-timing").textContent=`Issued: ${date(original.created_at)} · Information cutoff: ${date(original.qualifying_day_deadline)} · FIA final: Document 43.`;
    node("open-saved").disabled=false;node("verify-saved").disabled=false;message("Original FIA-assisted record available. Choose Open saved FIA forecast.");
  }catch(error){node("saved-timing").textContent="The stored record could not be verified.";message(error.message,true);}})();
})();
