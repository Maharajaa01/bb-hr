import{q as s,u as i,s as r}from"./index.BIplnHrt.js";import{F as n}from"./fingerprint.Cnp_5RkA.js";import{C as l,I as h}from"./indian-rupee.CK_jLj0f.js";import{C as p}from"./calendar-days.CMz5uNu-.js";import{U as d}from"./users-round.Beae3mK_.js";import{U as y}from"./users.BSSsGjvW.js";import{C as m}from"./clipboard-check.TxrNQrDI.js";import{C as k}from"./calendar-clock._OJK7v72.js";/**
 * @license lucide-vue-next v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */const f=s("ChartColumnIcon",[["path",{d:"M3 3v16a2 2 0 0 0 2 2h16",key:"c24i48"}],["path",{d:"M18 17V9",key:"2bz60n"}],["path",{d:"M13 17V5",key:"1frdt8"}],["path",{d:"M8 17v-3",key:"17ska0"}]]);/**
 * @license lucide-vue-next v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */const b=s("CircleUserIcon",[["circle",{cx:"12",cy:"12",r:"10",key:"1mglay"}],["circle",{cx:"12",cy:"10",r:"3",key:"ilqhr7"}],["path",{d:"M7 20.662V19a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v1.662",key:"154egf"}]]);/**
 * @license lucide-vue-next v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */const u=s("ClipboardListIcon",[["rect",{width:"8",height:"4",x:"8",y:"2",rx:"1",ry:"1",key:"tgr4d6"}],["path",{d:"M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2",key:"116196"}],["path",{d:"M12 11h4",key:"1jrz19"}],["path",{d:"M12 16h4",key:"n85exb"}],["path",{d:"M8 11h.01",key:"1dfujw"}],["path",{d:"M8 16h.01",key:"18s6g9"}]]);/**
 * @license lucide-vue-next v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */const C=s("FileClockIcon",[["path",{d:"M16 22h2a2 2 0 0 0 2-2V7l-5-5H6a2 2 0 0 0-2 2v3",key:"37hlfg"}],["path",{d:"M14 2v4a2 2 0 0 0 2 2h4",key:"tnqrlb"}],["circle",{cx:"8",cy:"16",r:"6",key:"10v15b"}],["path",{d:"M9.5 17.5 8 16.25V14",key:"1o80t2"}]]);/**
 * @license lucide-vue-next v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */const v=s("HouseIcon",[["path",{d:"M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8",key:"5wwlr5"}],["path",{d:"M3 10a2 2 0 0 1 .709-1.528l7-5.999a2 2 0 0 1 2.582 0l7 5.999A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z",key:"1d0kgt"}]]);/**
 * @license lucide-vue-next v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */const M=s("NetworkIcon",[["rect",{x:"16",y:"16",width:"6",height:"6",rx:"1",key:"4q2zg0"}],["rect",{x:"2",y:"16",width:"6",height:"6",rx:"1",key:"8cvhb9"}],["rect",{x:"9",y:"2",width:"6",height:"6",rx:"1",key:"1egb70"}],["path",{d:"M5 16v-3a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v3",key:"1jsf9p"}],["path",{d:"M12 12V8",key:"2874zd"}]]),g=[{to:"/",label:"Dashboard",icon:v,spot:"profile",access:"employee"},{to:"/check-in",label:"Check In/Out",icon:n,spot:"checkin",access:"employee"},{to:"/attendance",label:"Attendance",icon:l,spot:"attendance",access:"employee"},{to:"/salary",label:"Salary Slip",icon:h,spot:"salary",access:"employee"},{to:"/permissions",label:"Leave & Permission",icon:C,spot:"leave",access:"employee"},{to:"/holidays",label:"Holiday List",icon:p,spot:"holiday",access:"employee"},{to:"/hierarchy",label:"Company Hierarchy",icon:M,spot:"directory",access:"staff"},{to:"/directory",label:"Directory",icon:d,spot:"directory",access:"staff"},{to:"/team",label:"Team Attendance",icon:y,spot:"team",access:"team"},{to:"/approvals",label:"Approvals",icon:m,spot:"team",access:"team"},{to:"/check-in-report",label:"Check-in Report",icon:u,spot:"team",access:"report"},{to:"/hr",label:"HR Dashboard",icon:f,spot:"chart",access:"hr"},{to:"/hr/shifts",label:"Shift Planner",icon:k,spot:"attendance",access:"hr"},{to:"/profile",label:"My Profile",icon:b,spot:"profile"}],U={"/check-in":"brand","/attendance":"success","/salary":"brand","/permissions":"warning","/holidays":"lavender","/hierarchy":"lavender","/directory":"brand","/team":"success","/approvals":"warning","/hr":"lavender","/hr/shifts":"brand"};function z(){const a=i();function t(e){return e.access==="employee"?a.isEmployee:e.access==="staff"?a.isEmployee||a.isHr:e.access==="team"?a.hasTeamAccess:e.access==="hr"?a.isHr:e.access==="report"?a.canViewCheckinReport:!0}const o=r(()=>g.filter(t)),c=r(()=>o.value.filter(e=>["/check-in","/check-in-report","/permissions","/approvals","/attendance","/holidays","/team","/hr"].includes(e.to)).slice(0,5));return{items:o,actions:c,allowed:t}}export{b as C,v as H,U as N,u as a,z as u};
