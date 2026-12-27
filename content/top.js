// the big moving picture at the top of the front page: the line over the title is the clock
document.querySelectorAll(".rot").forEach(r=>{const S=[...r.querySelectorAll(".sd")],H=[...r.querySelectorAll(".hl")];if(S.length<2)return;let c=0;r.classList.add("go");
const go=n=>{c=(n+S.length)%S.length;[S,H].forEach(L=>L.forEach((e,i)=>e.classList.toggle("on",i==c)))};
H.forEach((h,i)=>{h.addEventListener("animationend",()=>go(c+1));h.addEventListener("pointerenter",e=>{if(e.pointerType=="mouse"&&i!=c)go(i)});h.addEventListener("focus",()=>{if(i!=c)go(i)})});
const p=r.querySelector(".ps");p.onclick=()=>p.setAttribute("aria-label",r.classList.toggle("stop")?"بجووڵێنە":"ڕایبگرە");
let x=null,y=0,m=0;r.addEventListener("touchstart",e=>{x=e.touches[0].clientX;y=e.touches[0].clientY;m=0},{passive:true});r.addEventListener("touchend",e=>{const q=e.changedTouches[0],d=q.clientX-x;if(Math.abs(d)>45&&Math.abs(d)>1.5*Math.abs(q.clientY-y)){m=1;go(c+(d>0?1:-1));setTimeout(()=>m=0,400)}},{passive:true});r.addEventListener("click",e=>{if(m)e.preventDefault()},true)});
// the parts further down rise in as they are reached
if("IntersectionObserver" in window&&self===top){const o=new IntersectionObserver(L=>L.forEach(e=>{if(e.isIntersecting){e.target.classList.add("in");o.unobserve(e.target)}}),{rootMargin:"0px 0px -6% 0px"});document.querySelectorAll('main>section[id^="hs-"]>.w').forEach(e=>{if(e.getBoundingClientRect().top>innerHeight){e.classList.add("rv");o.observe(e)}})}
