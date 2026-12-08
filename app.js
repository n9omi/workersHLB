const demo = false;
const choices = ['More work','Less work','No change','Mixed effects','Unsure or not applicable'];
const el = id => document.getElementById(id);
const bytes = text => Uint8Array.from(atob(text), c => c.charCodeAt(0));
const encode = value => btoa(String.fromCharCode(...new Uint8Array(value)));
async function seal(keyData, answer) {
  const key = await crypto.subtle.importKey('spki', bytes(keyData), {name:'RSA-OAEP',hash:'SHA-256'}, false, ['wrapKey']);
  const secret = await crypto.subtle.generateKey({name:'AES-GCM',length:256},true,['encrypt']);
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const body = await crypto.subtle.encrypt({name:'AES-GCM',iv},secret,new TextEncoder().encode(JSON.stringify(answer)));
  const wrapped = await crypto.subtle.wrapKey('raw',secret,key,'RSA-OAEP');
  return {iv:encode(iv),body:encode(body),wrapped:encode(wrapped)};
}
let simulated = [12,6,5,3,4];
function draw(counts, published) {
  const total = counts.reduce((a,b)=>a+b,0);
  el('summary').textContent = total ? total+' opted-in responses' : 'Waiting for the first group release.';
  el('chart').replaceChildren(...choices.map((label,i)=>{
    const li = document.createElement('li');
    li.textContent = label+' · '+counts[i]+(total?' ('+Math.round(100*counts[i]/total)+'%)':'');
    const bar = document.createElement('meter');
    bar.min = 0;
    bar.max = total || 1;
    bar.value = counts[i];
    bar.setAttribute('aria-hidden','true');
    li.append(bar);
    return li;
  }));
  el('release').textContent = published;
}
async function refresh() {
  if (demo) return draw(simulated,'Fictional results · this tab only');
  try {
    const res = await fetch('/results');
    if (!res.ok) throw Error();
    const data = await res.json();
    draw(data.counts,data.released ? 'Released '+data.released+' · checked every 5 seconds' : 'Source: Workers Hotline Bling survey');
  } catch {el('release').textContent='Results are temporarily unavailable.';}
}
const form=document.querySelector('form');
if(demo){
  el('mode').textContent='Rehearsal · hotline counts are fictional. Labor statistics are sourced from BLS.';
  el('privacy').textContent='This preview runs entirely in your tab. No response is transmitted.';
  form.querySelector('button').textContent='Try a private correspondence';
}
function syncConsent() {
  el('opt').disabled = !form.elements.impact.value;
  if (el('opt').disabled) el('opt').checked = false;
}
el('impact').onchange = syncConsent;
let pending;
form.onsubmit=async e=>{
  e.preventDefault();
  const button=form.querySelector('button');
  button.disabled=true;
  const answer={topic:el('sector').value,impact:form.elements.impact.value,note:el('note').value,opt:el('opt').checked};
  const background = {};
  for (const field of ['age_band', 'gender', 'employment']) {
    const value = form.elements[field].value;
    if (value) background[field] = value;
  }
  const race = Array.from(form.querySelectorAll('[name="race"]:checked'), item => item.value);
  if (race.length) background.race_ethnicity = race;
  if (Object.keys(background).length) answer.background = background;
  try {
    if(demo){if(answer.opt) simulated[choices.indexOf(answer.impact)]++;}
    else {
      if(!pending){
        const response=await fetch('/key');
        if(!response.ok) throw Error();
        pending=await seal((await response.json()).spki,answer);
      }
      for(const input of form.querySelectorAll('select,input,textarea')) input.disabled=true;
      const response=await fetch('/submit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(pending)});
      if(!response.ok) throw Error();
    }
    pending=null;
    for(const input of form.querySelectorAll('select,input,textarea')) input.disabled=false;
    form.reset();
    el('extras').open=false;
    el('background').open=false;
    syncConsent();
    el('status').textContent=demo?'Rehearsal complete. '+(answer.opt?'Your workload answer is in the chart.':'Your answer was excluded from the chart.'):'Encrypted response received. '+(answer.opt?'Your workload answer is eligible for the next group release.':'Your answers are excluded from public results.');
    await refresh();
  }catch{el('status').textContent='Delivery unconfirmed. Retry to send the same response.';}
  finally{button.disabled=false;}
};
refresh();
if(!demo)setInterval(refresh,5000);
