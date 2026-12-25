import{A as m,C as w,y as $}from"./c-D2BF7OZY.js";var g=["\u0627\u0644\u0623\u062D\u062F","\u0627\u0644\u0627\u062B\u0646\u064A\u0646","\u0627\u0644\u062B\u0644\u0627\u062B\u0627\u0621","\u0627\u0644\u0623\u0631\u0628\u0639\u0627\u0621","\u0627\u0644\u062E\u0645\u064A\u0633","\u0627\u0644\u062C\u0645\u0639\u0629","\u0627\u0644\u0633\u0628\u062A"],C=["Sunday","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"];function k(e,t){let a={date:e.date,time:e.time,venue:e.venue,address:e.address,map:e.map,label:e.split?e.split.l1:""};if(!e.split)return[a];let s={date:e.split.date||e.date,time:e.split.time||e.time,venue:e.split.venue,address:e.split.address,map:e.split.map,label:e.split.l2};return t&&t.party===1?[a]:t&&t.party===2?[s]:[a,s]}var v=e=>new Date(`${e.date}T${e.time||"20:00"}:00`).getTime();function D(e){if(!e)return"";let[t,a]=e.split(":").map(Number),s=(t+11)%12+1;return`\u0627\u0644\u0633\u0627\u0639\u0629 ${$(s)}${a?":"+$(String(a).padStart(2,"0")):""} ${t<12?"\u0635\u0628\u0627\u062D\u064B\u0627":t<15?"\u0638\u0647\u0631\u064B\u0627":t<18?"\u0639\u0635\u0631\u064B\u0627":"\u0645\u0633\u0627\u0621\u064B"}`}var T=e=>{if(!e)return"";let[t,a,s]=e.split("-").map(Number);return m(e,"ar").replace(/^\S+/,g[new Date(Date.UTC(t,a-1,s)).getUTCDay()])};function N(e,t,a,s){if(!e.date)return"";let[l,r,c]=e.date.split("-").map(Number),o=new Date(s),d=Math.round((Date.UTC(l,r-1,c)-Date.UTC(o.getFullYear(),o.getMonth(),o.getDate()))/864e5),i=new Date(Date.UTC(l,r-1,c)).getUTCDay();return t==="en"?`${d===0?"today":d===1?`tomorrow, ${C[i]},`:`on ${m(e.date,"en")}`}${e.time?" at "+w(e.time,"en"):""}`:a?`${d===0?"\u0627\u0644\u064A\u0648\u0645":d===1?`\u063A\u062F\u064B\u0627 ${g[i]}`:d===2?`\u0628\u0639\u062F \u063A\u062F ${g[i]}`:`\u064A\u0648\u0645 ${T(e.date)}`}${e.time?" "+D(e.time):""}`:`${d===0?"\u0627\u0644\u0646\u0647\u0627\u0631\u062F\u0647":d===1?`\u0628\u0643\u0631\u0629 ${m(e.date,"ar").split(" ")[0]}`:d===2?`\u0628\u0639\u062F \u0628\u0643\u0631\u0629 ${m(e.date,"ar").split(" ")[0]}`:`\u064A\u0648\u0645 ${m(e.date,"ar")}`}${e.time?" "+w(e.time,"ar"):""}`}var y=e=>e&&e.news&&["moved","wait","off"].includes(e.news.k)?e.news:null,E=e=>{let t=y(e);return!!t&&t.k!=="moved"},b=e=>[(e.venue||"").trim(),(e.address||"").trim()],H=(e,t)=>b(e).filter(Boolean).join(t==="en"?", ":"\u060C "),G=(e,t)=>e.date?m(e.date,t)+(e.time?(t==="en"?" at ":"\u060C ")+w(e.time,t):""):"";function S(e,t){let a=y(e);if(!a||a.k!=="moved")return[];let s=k(e,t),l=k({...a.was,split:a.was&&a.was.split?{...a.was.split}:null},a.was&&a.was.split?t:null),r=s.map((o,d)=>{let i=l[d]||l[0]||{},u=i.date!==o.date,f=!u&&(i.time||"")!==(o.time||"");return{label:s.length>1?o.label:"",was:i,now:o,day:u,hour:f,place:b(i).join("|")!==b(o).join("|"),set:!!a.from}}),c=r.filter(o=>o.day||o.hour||o.place||o.set);return c.length?c:r}var U={ar:{set:"\u0627\u062A\u062D\u062F\u062F \u0627\u0644\u0645\u064A\u0639\u0627\u062F",both:"\u0627\u0644\u0645\u064A\u0639\u0627\u062F \u0648\u0627\u0644\u0645\u0643\u0627\u0646 \u0627\u062A\u063A\u064A\u0651\u0631\u0648\u0627",day:"\u0627\u0644\u0645\u064A\u0639\u0627\u062F \u0627\u062A\u063A\u064A\u0651\u0631",hour:"\u0627\u0644\u0633\u0627\u0639\u0629 \u0627\u062A\u063A\u064A\u0651\u0631\u062A",place:"\u0627\u0644\u0645\u0643\u0627\u0646 \u0627\u062A\u063A\u064A\u0651\u0631",wait:"\u0627\u0644\u0645\u064A\u0639\u0627\u062F \u0627\u062A\u0623\u062C\u0644",off:"\u0627\u0644\u0645\u0646\u0627\u0633\u0628\u0629 \u0627\u062A\u0644\u063A\u062A"},en:{set:"We have a date",both:"New date and place",day:"New date",hour:"New time",place:"New place",wait:"The date is postponed",off:"The event is cancelled"}};function I(e,t,a){let s=y(e),l=U[a==="en"?"en":"ar"];if(!s)return"";if(s.k!=="moved")return l[s.k];if(s.from)return l.set;let r=S(e,t),c=r.some(o=>o.day)?"day":r.some(o=>o.hour)?"hour":"";return r.some(o=>o.place)?c?l.both:l.place:l[c||"day"]}var W={eg:{moved:`\u0623\u0647\u0644\u064B\u0627 {name} \u{1F90D}
\u062D\u0635\u0644 \u062A\u063A\u064A\u064A\u0631 \u0641\u064A {title}:
{changes}
{note}
{cta}
{link}`,set:`\u0623\u0647\u0644\u064B\u0627 {name} \u{1F90D}
\u0627\u062A\u062D\u062F\u062F \u0645\u064A\u0639\u0627\u062F {title}:
{changes}
{note}
{cta}
{link}`,wait:`\u0623\u0647\u0644\u064B\u0627 {name} \u{1F90D}
\u062D\u0628\u064A\u0646\u0627 \u0646\u0628\u0644\u0651\u063A\u0643 \u0625\u0646 \u0645\u064A\u0639\u0627\u062F {title} \u0627\u062A\u0623\u062C\u0644\u060C \u0648\u0647\u0646\u0628\u0639\u062A\u0644\u0643 \u0627\u0644\u0645\u064A\u0639\u0627\u062F \u0627\u0644\u062C\u062F\u064A\u062F \u0623\u0648\u0644 \u0645\u0627 \u0646\u062D\u062F\u062F\u0647.
{note}
\u0645\u0639\u0644\u0634 \u0639\u0644\u0649 \u0627\u0644\u062A\u063A\u064A\u064A\u0631\u060C \u0648\u0645\u0633\u062A\u0646\u064A\u064A\u0646 \u0646\u0634\u0648\u0641\u0643.
\u062F\u0639\u0648\u062A\u0643 \u0639\u0644\u0649 \u0646\u0641\u0633 \u0627\u0644\u0644\u064A\u0646\u0643:
{link}`,off:`\u0623\u0647\u0644\u064B\u0627 {name}
\u0628\u0646\u0639\u062A\u0630\u0631\u0644\u0643\u060C \u0627\u0636\u0637\u0631\u064A\u0646\u0627 \u0646\u0644\u063A\u064A {title}.
{note}
\u0634\u0643\u0631\u064B\u0627 \u0639\u0644\u0649 \u0645\u062D\u0628\u062A\u0643 \u0648\u0648\u0642\u0648\u0641\u0643 \u062C\u0646\u0628\u0646\u0627.`},gulf:{moved:`\u0647\u0644\u0627 {name} \u{1F90D}
\u0635\u0627\u0631 \u062A\u063A\u064A\u064A\u0631 \u0641\u064A {title}:
{changes}
{note}
{cta}
{link}`,set:`\u0647\u0644\u0627 {name} \u{1F90D}
\u062A\u062D\u062F\u062F \u0645\u0648\u0639\u062F {title}:
{changes}
{note}
{cta}
{link}`,wait:`\u0647\u0644\u0627 {name} \u{1F90D}
\u0646\u062D\u0628 \u0646\u0628\u0644\u063A\u0643 \u0625\u0646 \u0645\u0648\u0639\u062F {title} \u062A\u0623\u062C\u0651\u0644\u060C \u0648\u0628\u0646\u0631\u0633\u0644 \u0644\u0643 \u0627\u0644\u0645\u0648\u0639\u062F \u0627\u0644\u062C\u062F\u064A\u062F \u0623\u0648\u0644 \u0645\u0627 \u064A\u062A\u062D\u062F\u062F.
{note}
\u0646\u0639\u062A\u0630\u0631 \u0639\u0644\u0649 \u0627\u0644\u062A\u063A\u064A\u064A\u0631\u060C \u0648\u0646\u0646\u062A\u0638\u0631 \u0634\u0648\u0641\u062A\u0643.
\u062F\u0639\u0648\u062A\u0643 \u0639\u0644\u0649 \u0646\u0641\u0633 \u0627\u0644\u0631\u0627\u0628\u0637:
{link}`,off:`\u0647\u0644\u0627 {name}
\u0646\u0639\u062A\u0630\u0631 \u0645\u0646\u0643\u060C \u0627\u0636\u0637\u0631\u064A\u0646\u0627 \u0646\u0644\u063A\u064A {title}.
{note}
\u0634\u0643\u0631\u064B\u0627 \u0639\u0644\u0649 \u0645\u062D\u0628\u062A\u0643 \u0648\u0648\u0642\u0641\u062A\u0643 \u0645\u0639\u0646\u0627.`},en:{moved:`Hello {name} \u{1F90D}
There's a change of plans for {title}:
{changes}
{note}
{cta}
{link}`,set:`Hello {name} \u{1F90D}
We have a date for {title}:
{changes}
{note}
{cta}
{link}`,wait:`Hello {name} \u{1F90D}
We had to postpone {title}, and we'll send you the new date as soon as it's set.
{note}
Sorry for the change. We can't wait to see you.
Your invitation stays on the same link:
{link}`,off:`Hello {name}
We're sorry to let you know that {title} has been cancelled.
{note}
Thank you for your love and understanding.`}},F={eg:{yes:"\u064A\u0627\u0631\u064A\u062A \u062A\u0623\u0643\u0651\u062F \u0625\u0646\u0643 \u0644\u0633\u0647 \u062C\u0627\u064A \u0645\u0646 \u0647\u0646\u0627:",no:"\u0644\u0648 \u0627\u0644\u0645\u064A\u0639\u0627\u062F \u0627\u0644\u062C\u062F\u064A\u062F \u064A\u0646\u0627\u0633\u0628\u0643\u060C \u063A\u064A\u0651\u0631 \u0631\u062F\u0651\u0643 \u0645\u0646 \u0647\u0646\u0627:",place:"\u0644\u0648 \u0627\u0644\u0645\u0643\u0627\u0646 \u0627\u0644\u062C\u062F\u064A\u062F \u064A\u0646\u0627\u0633\u0628\u0643\u060C \u063A\u064A\u0651\u0631 \u0631\u062F\u0651\u0643 \u0645\u0646 \u0647\u0646\u0627:",new:"\u0623\u0643\u0651\u062F \u062D\u0636\u0648\u0631\u0643 \u0645\u0646 \u0647\u0646\u0627:"},gulf:{yes:"\u0646\u062A\u0645\u0646\u0649 \u062A\u0623\u0643\u062F \u062D\u0636\u0648\u0631\u0643 \u0645\u0646 \u062C\u062F\u064A\u062F \u0645\u0646 \u0647\u0646\u0627:",no:"\u0625\u0630\u0627 \u0627\u0644\u0645\u0648\u0639\u062F \u0627\u0644\u062C\u062F\u064A\u062F \u064A\u0646\u0627\u0633\u0628\u0643\u060C \u063A\u064A\u0651\u0631 \u0631\u062F\u0643 \u0645\u0646 \u0647\u0646\u0627:",place:"\u0625\u0630\u0627 \u0627\u0644\u0645\u0643\u0627\u0646 \u0627\u0644\u062C\u062F\u064A\u062F \u064A\u0646\u0627\u0633\u0628\u0643\u060C \u063A\u064A\u0651\u0631 \u0631\u062F\u0643 \u0645\u0646 \u0647\u0646\u0627:",new:"\u0623\u0643\u0651\u062F \u062D\u0636\u0648\u0631\u0643 \u0645\u0646 \u0647\u0646\u0627:"},en:{yes:"Please let us know you can still come:",no:"If the new date works for you, change your reply here:",place:"If the new place works for you, change your reply here:",new:"Please let us know if you can come:"}},M=e=>e.k==="moved"&&e.from?"set":e.k,_=(e,t)=>W[t][M(e)];function B(e,t,a,s=Date.now()){let l=y(e);if(!l)return{};let r=a==="en",c=a==="gulf",o=n=>c?T(n.date):m(n.date,r?"en":"ar"),d=n=>c?D(n.time):w(n.time,r?"en":"ar"),i=r?{d:"New date",t:"Date",p:"New place",s:"Place",i:"instead of"}:c?{d:"\u0627\u0644\u0645\u0648\u0639\u062F \u0627\u0644\u062C\u062F\u064A\u062F",t:"\u0627\u0644\u0645\u0648\u0639\u062F",p:"\u0627\u0644\u0645\u0643\u0627\u0646 \u0627\u0644\u062C\u062F\u064A\u062F",s:"\u0627\u0644\u0645\u0643\u0627\u0646",i:"\u0628\u062F\u0644\u064B\u0627 \u0645\u0646"}:{d:"\u0627\u0644\u0645\u064A\u0639\u0627\u062F \u0627\u0644\u062C\u062F\u064A\u062F",t:"\u0627\u0644\u0645\u064A\u0639\u0627\u062F",p:"\u0627\u0644\u0645\u0643\u0627\u0646 \u0627\u0644\u062C\u062F\u064A\u062F",s:"\u0627\u0644\u0645\u0643\u0627\u0646",i:"\u0628\u062F\u0644"},u=S(e,t),f=[];for(let n of u){let x=n.label?n.label+" \xB7 ":"";if(n.day||n.hour||n.set){let p=n.set?"":n.day?o(n.was):d(n.was);f.push(`\u{1F4C5} ${x}${n.set?i.t:i.d}: ${N(n.now,r?"en":"ar",c,s).replace(/^on /,"")}${p?` (${i.i} ${p})`:""}`)}if(n.place||n.set){let p=H(n.now,r?"en":"ar");p&&f.push(`\u{1F4CD} ${x}${n.place&&!n.set?i.p:i.s}: ${p}`),p&&(n.now.map||"").trim()&&f.push(n.now.map.trim())}}let h=F[a],O=u.length>0&&u.every(n=>n.place&&!n.day&&!n.hour&&!n.set);return{changes:f.join(`
`),note:(l.note||"").trim(),cta:["yes","maybe"].includes(t.status)?h.yes:t.status==="no"?O?h.place:h.no:h.new}}export{k as a,v as b,N as c,y as d,E as e,H as f,G as g,S as h,I as i,_ as j,B as k};
