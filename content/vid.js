// a video starts to play, without sound, while the mouse rests on it (not on phones)
(()=>{if(!matchMedia("(hover:hover) and (pointer:fine)").matches||navigator.connection&&navigator.connection.saveData)return;let t,f,at;
const off=()=>{clearTimeout(t);if(f)f.remove();f=at=null};
document.addEventListener("pointerover",e=>{if(e.pointerType!=="mouse")return;const q=e.target.closest&&(e.target.closest("li.k")||e.target.closest(".vids")),b=q&&(q.matches("li")?q.querySelector(".vd"):q.querySelector(".sd.on"));if(!b)return off();if(b===at)return;off();
const i=b.querySelector("img"),m=i&&i.src.match(/\/vi\/([\w-]{11})\//);if(!m)return;at=b;
t=setTimeout(()=>{f=document.createElement("iframe");f.className="vpv";f.tabIndex=-1;f.setAttribute("aria-hidden","true");f.allow="autoplay; encrypted-media";f.src="https://www.youtube-nocookie.com/embed/"+m[1]+"?autoplay=1&mute=1&controls=0&start=12&playsinline=1&rel=0&disablekb=1&iv_load_policy=3";b.append(f)},450)});
document.documentElement.addEventListener("pointerleave",off);addEventListener("pagehide",off)})();
