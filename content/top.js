// the two news slideshows at the top of the front page
(()=>{const still=matchMedia("(prefers-reduced-motion:reduce)").matches,esc=t=>String(t).replace(/[<&"]/g,c=>({"<":"&lt;","&":"&amp;",'"':"&quot;"}[c]));
const svg=d=>`<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg>`;
document.querySelectorAll(".nw").forEach((box,nth)=>{const ul=box.querySelector("ul");if(!ul)return;
const j=box.querySelector("script");   // from the archive: another four every day, the same for everybody
if(j){const P=JSON.parse(j.textContent),d=new Date,day=Math.floor(Date.UTC(d.getFullYear(),d.getMonth(),d.getDate())/864e5),n=Math.min(4,P.length);
ul.innerHTML=Array.from({length:n},(_,i)=>P[(day*n+i)%P.length]).map((x,i)=>`<li${i?"":' class="on"'}><a href="${esc(x[0])}"><img src="${esc(x[2])}" alt="" referrerpolicy="no-referrer" onerror="this.remove()"><div><h3>${esc(x[1])}</h3><small>${esc(x[3])}</small></div></a></li>`).join("")}
const S=[...ul.children],N=S.length;if(N<2)return;let i=0,stop=still,over=false,t=0;const c=box.querySelector(".nc");
const btn=(d,l,f)=>{const b=document.createElement("button");b.type="button";b.innerHTML=svg(d);b.setAttribute("aria-label",l);b.onclick=f;c.append(b);return b};
const go=n=>{S[i].className="";i=(n+N)%N;S[i].className="on";num.textContent=(i+1)+" / "+N;t=performance.now()};
btn("m9 5 7 7-7 7","بابەتی پێشوو",()=>go(i-1));const num=document.createElement("span");num.textContent="1 / "+N;c.append(num);btn("m15 5-7 7 7 7","بابەتی دواتر",()=>go(i+1));
const p=btn("","",()=>{stop=!stop;lab();t=performance.now()}),lab=()=>{p.innerHTML=svg(stop?"M8 5v14l11-7z":"M8 5v14M16 5v14");p.setAttribute("aria-label",stop?"بجووڵێنە":"ڕایبگرە")};lab();
box.addEventListener("pointerenter",e=>{if(e.pointerType=="mouse")over=true});box.addEventListener("pointerleave",()=>{over=false;t=performance.now()});
let x0=null,y0=0,mv=false;ul.addEventListener("touchstart",e=>{x0=e.touches[0].clientX;y0=e.touches[0].clientY;mv=false},{passive:true});
ul.addEventListener("touchend",e=>{if(x0===null)return;const q=e.changedTouches[0],dx=q.clientX-x0,dy=q.clientY-y0;x0=null;if(Math.abs(dx)>45&&Math.abs(dx)>Math.abs(dy)*1.5){mv=true;go(i+(dx>0?1:-1));setTimeout(()=>mv=false,400)}},{passive:true});ul.addEventListener("click",e=>{if(mv)e.preventDefault()},true);
t=performance.now()+nth*3000;   // the two do not change at the same moment
setInterval(()=>{if(!stop&&!over&&!document.hidden&&!box.contains(document.activeElement)&&performance.now()-t>6500)go(i+1)},500)})})();
