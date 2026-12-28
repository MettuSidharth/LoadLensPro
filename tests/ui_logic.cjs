/* UI DOM contract using actual computed outputs, not visual browser rendering. */
const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm"),assert=require("node:assert/strict");
const root=path.resolve(__dirname,".."),html=fs.readFileSync(path.join(root,"web/index.html"),"utf8");
class Node{constructor(tag){this.tag=tag;this.children=[];this.attrs={};this.style={};this.listeners={};this.value="";this.textContent="";this.hidden=false;this.className=""}append(...n){this.children.push(...n)}replaceChildren(...n){this.children=[...n]}setAttribute(k,v){this.attrs[k]=v}addEventListener(k,f){this.listeners[k]=f}querySelector(k){return this.children.find(n=>n.attrs.id===k.slice(1))||null}getBoundingClientRect(){return{left:0,width:940}}emit(k,e={}){return this.listeners[k](e)}}
const dom=Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new Node(m[1])]));
dom.duration.value="168";dom.shift.value="0";dom.dashboard.hidden=true;
const doc={getElementById:id=>{assert.ok(dom[id],`missing ${id}`);return dom[id]},createElement:t=>new Node(t),createElementNS:(_,t)=>new Node(t)};
const fetch=async url=>{const m=url.match(/^\/api\/(appliance_be|whole_home_fr)\/(results|runtime)$/);let file=url==="/api/provenance"?"provenance.json":m?m[1]+"_"+m[2]+".json":null;assert.ok(file);return{ok:true,json:async()=>JSON.parse(fs.readFileSync(path.join(root,"data",file),"utf8"))}};
const ctx={document:doc,fetch,console};vm.createContext(ctx);vm.runInContext(fs.readFileSync(path.join(root,"web/app.js"),"utf8"),ctx);
const tick=()=>new Promise(r=>setImmediate(r));
(async()=>{await tick();assert.equal(dom.dashboard.hidden,false);assert.equal(dom.kpis.children.length,4);assert.equal(dom.model.children.length,10);assert.equal(dom.band.children.length,4);assert.equal(dom.plot.children.filter(x=>x.tag==="path").length,2);assert.equal(dom.plot.children.filter(x=>x.tag==="polygon").length,1);
const be=dom.visibleMAE.textContent;dom.model.value="Persistence";dom.model.emit("input");assert.notEqual(dom.visibleMAE.textContent,be);
dom.duration.value="48";dom.duration.emit("input");assert.match(dom.plotTitle.textContent,/48 hours/);dom.band.value="Fixed absolute";dom.band.emit("input");assert.equal(dom.plot.children.filter(x=>x.tag==="polygon").length,1);
dom.reset.emit("click");assert.equal(dom.visibleMAE.textContent,be);dom.plot.emit("keydown",{key:"ArrowRight",preventDefault(){}});assert.match(dom.detail.textContent,/actual/);
await dom.fr.emit("click");await tick();assert.equal(dom.dashboard.hidden,false);assert.match(dom.fr.className,/active/);assert.equal(dom.kpis.children[0].children[1].textContent,"2,075,259");assert.ok(dom.leader.children.length);assert.ok(dom.intervals.children.length);assert.ok(dom.faults.children.length);assert.ok(dom.drift.children.length);
dom.shift.value="500";dom.shift.emit("input");assert.match(dom.dates.textContent,/2010|2009/);dom.plot.emit("pointermove",{clientX:410});assert.match(dom.detail.textContent,/router:/);
await dom.be.emit("click");await tick();assert.equal(dom.kpis.children[0].children[1].textContent,"19,735");
console.log("UI logic verified: dataset change, real output tables, model selection, uncertainty band, window slide, reset, pointer/keyboard detail (DOM contract only).");
})().catch(e=>{console.error(e);process.exitCode=1});
