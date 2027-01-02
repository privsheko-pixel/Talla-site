import{A as p,C as y,V as k,X as g,Y as v,Z as x}from"./c-47CP5EUR.js";var m=e=>e&&e.news&&["moved","wait","off"].includes(e.news.k)?e.news:null,I=e=>{let t=m(e);return!!t&&t.k!=="moved"},b=e=>[(e.venue||"").trim(),(e.address||"").trim()],N=(e,t)=>b(e).filter(Boolean).join(t==="en"?", ":"\u060C "),M=(e,t,o)=>e.date?(o&&t!=="en"?v(e.date):p(e.date,t))+(e.time?(t==="en"?" at ":"\u060C ")+(o&&t!=="en"?g(e.time):y(e.time,t)):""):"";function T(e,t){let o=m(e);if(!o||o.k!=="moved")return[];let r=k(e,t),l=k({...o.was,split:o.was&&o.was.split?{...o.was.split}:null},o.was&&o.was.split?t:null),s=r.map((a,h)=>{let i=l[h]||l[0]||{},f=i.date!==a.date,u=!f&&(i.time||"")!==(a.time||"");return{label:r.length>1?a.label:"",was:i,now:a,day:f,hour:u,place:b(i).join("|")!==b(a).join("|"),set:!!o.from}}),c=s.filter(a=>a.day||a.hour||a.place||a.set);return c.length?c:s}var O={ar:{set:"\u0627\u062A\u062D\u062F\u062F \u0627\u0644\u0645\u064A\u0639\u0627\u062F",both:"\u0627\u0644\u0645\u064A\u0639\u0627\u062F \u0648\u0627\u0644\u0645\u0643\u0627\u0646 \u0627\u062A\u063A\u064A\u0651\u0631\u0648\u0627",day:"\u0627\u0644\u0645\u064A\u0639\u0627\u062F \u0627\u062A\u063A\u064A\u0651\u0631",hour:"\u0627\u0644\u0633\u0627\u0639\u0629 \u0627\u062A\u063A\u064A\u0651\u0631\u062A",place:"\u0627\u0644\u0645\u0643\u0627\u0646 \u0627\u062A\u063A\u064A\u0651\u0631",wait:"\u0627\u0644\u0645\u064A\u0639\u0627\u062F \u0627\u062A\u0623\u062C\u0644",off:"\u0627\u0644\u0645\u0646\u0627\u0633\u0628\u0629 \u0627\u062A\u0644\u063A\u062A"},gulf:{set:"\u062A\u062D\u062F\u0651\u062F \u0627\u0644\u0645\u0648\u0639\u062F",both:"\u062A\u063A\u064A\u0651\u0631 \u0627\u0644\u0645\u0648\u0639\u062F \u0648\u0627\u0644\u0645\u0643\u0627\u0646",day:"\u062A\u063A\u064A\u0651\u0631 \u0627\u0644\u0645\u0648\u0639\u062F",hour:"\u062A\u063A\u064A\u0651\u0631 \u0627\u0644\u0648\u0642\u062A",place:"\u062A\u063A\u064A\u0651\u0631 \u0627\u0644\u0645\u0643\u0627\u0646",wait:"\u062A\u0623\u062C\u0651\u0644 \u0627\u0644\u0645\u0648\u0639\u062F",off:"\u062A\u0645 \u0625\u0644\u063A\u0627\u0621 \u0627\u0644\u0645\u0646\u0627\u0633\u0628\u0629"},en:{set:"We have a date",both:"New date and place",day:"New date",hour:"New time",place:"New place",wait:"The date is postponed",off:"The event is cancelled"}};function S(e,t,o){let r=m(e),l=O[o==="en"?"en":o==="gulf"?"gulf":"ar"];if(!r)return"";if(r.k!=="moved")return l[r.k];if(r.from)return l.set;let s=T(e,t),c=s.some(a=>a.day)?"day":s.some(a=>a.hour)?"hour":"";return s.some(a=>a.place)?c?l.both:l.place:l[c||"day"]}var W={eg:{moved:`\u0623\u0647\u0644\u064B\u0627 {name} \u{1F90D}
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
Thank you for your love and understanding.`}},D={eg:{yes:"\u064A\u0627\u0631\u064A\u062A \u062A\u0623\u0643\u0651\u062F \u0625\u0646\u0643 \u0644\u0633\u0647 \u062C\u0627\u064A \u0645\u0646 \u0647\u0646\u0627:",no:"\u0644\u0648 \u0627\u0644\u0645\u064A\u0639\u0627\u062F \u0627\u0644\u062C\u062F\u064A\u062F \u064A\u0646\u0627\u0633\u0628\u0643\u060C \u063A\u064A\u0651\u0631 \u0631\u062F\u0651\u0643 \u0645\u0646 \u0647\u0646\u0627:",place:"\u0644\u0648 \u0627\u0644\u0645\u0643\u0627\u0646 \u0627\u0644\u062C\u062F\u064A\u062F \u064A\u0646\u0627\u0633\u0628\u0643\u060C \u063A\u064A\u0651\u0631 \u0631\u062F\u0651\u0643 \u0645\u0646 \u0647\u0646\u0627:",new:"\u0623\u0643\u0651\u062F \u062D\u0636\u0648\u0631\u0643 \u0645\u0646 \u0647\u0646\u0627:"},gulf:{yes:"\u0646\u062A\u0645\u0646\u0649 \u062A\u0623\u0643\u062F \u062D\u0636\u0648\u0631\u0643 \u0645\u0646 \u062C\u062F\u064A\u062F \u0645\u0646 \u0647\u0646\u0627:",no:"\u0625\u0630\u0627 \u0627\u0644\u0645\u0648\u0639\u062F \u0627\u0644\u062C\u062F\u064A\u062F \u064A\u0646\u0627\u0633\u0628\u0643\u060C \u063A\u064A\u0651\u0631 \u0631\u062F\u0643 \u0645\u0646 \u0647\u0646\u0627:",place:"\u0625\u0630\u0627 \u0627\u0644\u0645\u0643\u0627\u0646 \u0627\u0644\u062C\u062F\u064A\u062F \u064A\u0646\u0627\u0633\u0628\u0643\u060C \u063A\u064A\u0651\u0631 \u0631\u062F\u0643 \u0645\u0646 \u0647\u0646\u0627:",new:"\u0623\u0643\u0651\u062F \u062D\u0636\u0648\u0631\u0643 \u0645\u0646 \u0647\u0646\u0627:"},en:{yes:"Please let us know you can still come:",no:"If the new date works for you, change your reply here:",place:"If the new place works for you, change your reply here:",new:"Please let us know if you can come:"}},j=e=>e.k==="moved"&&e.from?"set":e.k,B=(e,t)=>W[t][j(e)];function C(e,t,o,r=Date.now()){let l=m(e);if(!l)return{};let s=o==="en",c=o==="gulf",a=n=>c?v(n.date):p(n.date,s?"en":"ar"),h=n=>c?g(n.time):y(n.time,s?"en":"ar"),i=s?{d:"New date",t:"Date",p:"New place",s:"Place",i:"instead of"}:c?{d:"\u0627\u0644\u0645\u0648\u0639\u062F \u0627\u0644\u062C\u062F\u064A\u062F",t:"\u0627\u0644\u0645\u0648\u0639\u062F",p:"\u0627\u0644\u0645\u0643\u0627\u0646 \u0627\u0644\u062C\u062F\u064A\u062F",s:"\u0627\u0644\u0645\u0643\u0627\u0646",i:"\u0628\u062F\u0644\u064B\u0627 \u0645\u0646"}:{d:"\u0627\u0644\u0645\u064A\u0639\u0627\u062F \u0627\u0644\u062C\u062F\u064A\u062F",t:"\u0627\u0644\u0645\u064A\u0639\u0627\u062F",p:"\u0627\u0644\u0645\u0643\u0627\u0646 \u0627\u0644\u062C\u062F\u064A\u062F",s:"\u0627\u0644\u0645\u0643\u0627\u0646",i:"\u0628\u062F\u0644"},f=T(e,t),u=[];for(let n of f){let $=n.label?n.label+" \xB7 ":"";if(n.day||n.hour||n.set){let w=n.set?"":n.day?a(n.was):h(n.was);u.push(`\u{1F4C5} ${$}${n.set?i.t:i.d}: ${x(n.now,s?"en":"ar",c,r).replace(/^on /,"")}${w?` (${i.i} ${w})`:""}`)}if(n.place||n.set){let w=N(n.now,s?"en":"ar");w&&u.push(`\u{1F4CD} ${$}${n.place&&!n.set?i.p:i.s}: ${w}`),w&&(n.now.map||"").trim()&&u.push(n.now.map.trim())}}let d=D[o],H=f.length>0&&f.every(n=>n.place&&!n.day&&!n.hour&&!n.set);return{changes:u.join(`
`),note:(l.note||"").trim(),cta:["yes","maybe"].includes(t.status)?d.yes:t.status==="no"?H?d.place:d.no:d.new}}export{m as a,I as b,N as c,M as d,T as e,S as f,B as g,C as h};
