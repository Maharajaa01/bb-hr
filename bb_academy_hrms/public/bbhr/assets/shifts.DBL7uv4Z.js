import{q as f}from"./index.oYIK4C13.js";/**
 * @license lucide-vue-next v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */const m=f("MoonIcon",[["path",{d:"M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z",key:"a7tn18"}]]);/**
 * @license lucide-vue-next v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */const p=f("SunIcon",[["circle",{cx:"12",cy:"12",r:"4",key:"4exip2"}],["path",{d:"M12 2v2",key:"tus03m"}],["path",{d:"M12 20v2",key:"1lh1kg"}],["path",{d:"m4.93 4.93 1.41 1.41",key:"149t6j"}],["path",{d:"m17.66 17.66 1.41 1.41",key:"ptbguv"}],["path",{d:"M2 12h2",key:"1t8f8n"}],["path",{d:"M20 12h2",key:"1q8mjw"}],["path",{d:"m6.34 17.66-1.41 1.41",key:"1m8zz5"}],["path",{d:"m19.07 4.93-1.41 1.41",key:"1shlcs"}]]);/**
 * @license lucide-vue-next v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */const k=f("SunriseIcon",[["path",{d:"M12 2v8",key:"1q4o3n"}],["path",{d:"m4.93 10.93 1.41 1.41",key:"2a7f42"}],["path",{d:"M2 18h2",key:"j10viu"}],["path",{d:"M20 18h2",key:"wocana"}],["path",{d:"m19.07 10.93-1.41 1.41",key:"15zs5n"}],["path",{d:"M22 22H2",key:"19qnx5"}],["path",{d:"m8 6 4-4 4 4",key:"ybng9g"}],["path",{d:"M16 18a4 4 0 0 0-8 0",key:"1lzouq"}]]);/**
 * @license lucide-vue-next v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */const y=f("SunsetIcon",[["path",{d:"M12 10V2",key:"16sf7g"}],["path",{d:"m4.93 10.93 1.41 1.41",key:"2a7f42"}],["path",{d:"M2 18h2",key:"j10viu"}],["path",{d:"M20 18h2",key:"wocana"}],["path",{d:"m19.07 10.93-1.41 1.41",key:"15zs5n"}],["path",{d:"M22 22H2",key:"19qnx5"}],["path",{d:"m16 6-4 4-4-4",key:"6wukr"}],["path",{d:"M16 18a4 4 0 0 0-8 0",key:"1lzouq"}]]),o=24*60;function r(n){const t=/^(\d{1,2}):(\d{2})/.exec(n||"");return t?(+t[1]*60+ +t[2])%o:NaN}function u(n,t){const e=r(n);let a=r(t);return a<=e&&(a+=o),[e,a]}function l(n,t){const[e,a]=u(n.start,n.end),[s,i]=u(t.start,t.end);return[-o,0,o].some(c=>e<i+c&&s+c<a)}function M(n,t,e,a){return(!t||t>=e)&&(!a||a>=n)}function S(n,t){return r(t)<=r(n)}function d(n){const t=r(n);if(Number.isNaN(t))return"—";const e=Math.floor(t/60);return`${e%12||12}:${String(t%60).padStart(2,"0")} ${e>=12?"PM":"AM"}`}function $(n,t){return`${d(n)} – ${d(t)}`}function v(n,t){return`BBA ${d(n)} - ${d(t)}`}function N(n){const t=r(n),e=Number.isNaN(t)?9*60:t,a=Math.floor(e/60);return{hour:a%12||12,minute:e%60,meridiem:a>=12?"PM":"AM"}}function w({hour:n,minute:t,meridiem:e}){const a=n%12+(e==="PM"?12:0);return`${String(a).padStart(2,"0")}:${String(t).padStart(2,"0")}`}function x(n,t){const[e,a]=u(n,t),s=a-e,i=Math.floor(s/60),c=s%60;return[i?`${i} h`:"",c?`${c} m`:""].filter(Boolean).join(" ")||"0 m"}function b(n){var t;return(t=n.sessions)!=null&&t.length?n.sessions:[{start:n.start,end:n.end}]}function j(n){return b(n).reduce((t,e)=>{const[a,s]=u(e.start,e.end);return t+s-a},0)}function q(n){const t=Math.floor(n/60),e=n%60;return[t?`${t} h`:"",e?`${e} m`:""].filter(Boolean).join(" ")||"0 m"}const h=[{key:"morning",label:"Morning",icon:k,chip:"bg-amber-50 text-amber-800 border-amber-200",bar:"bg-amber-400",soft:"bg-amber-100"},{key:"midday",label:"Afternoon",icon:p,chip:"bg-sky-50 text-sky-800 border-sky-200",bar:"bg-sky-500",soft:"bg-sky-100"},{key:"evening",label:"Evening",icon:y,chip:"bg-fuchsia-50 text-fuchsia-800 border-fuchsia-200",bar:"bg-fuchsia-500",soft:"bg-fuchsia-100"},{key:"night",label:"Night",icon:m,chip:"bg-indigo-50 text-indigo-800 border-indigo-200",bar:"bg-indigo-500",soft:"bg-indigo-100"}];function P(n){const t=r(n)/60;return t>=4&&t<11?h[0]:t>=11&&t<15?h[1]:t>=15&&t<19?h[2]:h[3]}function z(n,t){const[e,a]=u(n,t),s=i=>i/o*100;return a<=o?[{left:s(e),width:s(a-e)}]:[{left:s(e),width:s(o-e)},{left:0,width:s(a-o)}]}export{o as D,h as P,y as S,p as a,k as b,d as c,r as d,v as e,M as f,l as g,x as h,b as i,z as j,S as k,N as l,q as m,w as n,P as p,u as s,$ as t,j as w};
