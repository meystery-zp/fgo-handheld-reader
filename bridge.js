(()=>{
const id=new URLSearchParams(location.search).get('script')
const rewrite=u=>/^https:\/\/(api|static)\.atlasacademy\.io\//.test(u)?'/cache?id='+id+'&url='+encodeURIComponent(u):u
const orig=window.fetch.bind(window)
window.fetch=(input,opt)=>{
 const url=input instanceof Request?input.url:String(input)
 return orig(rewrite(url)===url?input:rewrite(url),opt)
}
for(const proto of [HTMLImageElement.prototype,HTMLMediaElement.prototype,HTMLSourceElement.prototype]){
 const d=Object.getOwnPropertyDescriptor(proto,'src')
 if(d?.set)Object.defineProperty(proto,'src',{...d,set(u){d.set.call(this,rewrite(u))}})
}
let last=0,index=0,previous=[]
function save(){
 const s=window.__FGO_PLAYER__?.getState()
 if(new URLSearchParams(location.search).get('script')!==id||!s||s.loading||!s.step||s.step===last)return
 last=s.step
 orig('/api',{method:'POST',keepalive:true,body:JSON.stringify({id,op:'save',mode:'stage',step:last})}).catch(()=>last=0)
}
setInterval(save,500)
addEventListener('pagehide',save)
function back(){save();location.replace('/shelf')}
function control(k){
 const choices=[...document.querySelectorAll('.choice-btn')]
 if(k==='Backspace'||k==='Home'){back();return true}
 if(k==='Escape'&&!document.querySelector('.modal-panel,.history-panel,.settings-panel')){back();return true}
 if(choices.length&&['ArrowDown','ArrowUp','Enter','ArrowRight'].includes(k)){
   if(k==='Enter'||k==='ArrowRight'){choices[index%choices.length].click();index=0}
   else {index=(index+(k==='ArrowDown'?1:-1)+choices.length)%choices.length;choices.forEach((b,i)=>b.style.outline=i===index?'3px solid gold':'');choices[index].focus()}
   return true
 }
}
addEventListener('keydown',e=>{if(control(e.key)){e.preventDefault();e.stopImmediatePropagation()}},true)
addEventListener('DOMContentLoaded',()=>{
 const b=document.createElement('button');b.textContent='‹  书库';b.style.cssText='position:fixed;z-index:99999;left:8px;top:8px;color:white;background:#061524ad;border:1px solid #6f9eba;padding:9px 16px;border-radius:6px'
 b.style.top='48px'
 b.onclick=back;document.body.append(b)
 const fix=b.cloneNode(false)
 fix.style.top='90px';fix.textContent='修复立绘'
 fix.onclick=async()=>{
  const active=new URLSearchParams(location.search).get('script')
  if(!active||!confirm('检查本节立绘并联网补齐缺失图片？完成后重新载入当前进度。'))return
  fix.disabled=true;fix.textContent='检查中…'
  try{
   const response=await orig('/api',{method:'POST',body:JSON.stringify({op:'repair',id:active})})
   const r=await response.json()
   if(!response.ok)throw Error(r.error)
   if(r.missing.length)alert('仍缺少立绘 ID '+r.missing.join('、'))
   const url=new URL(location.href)
   if(active===url.searchParams.get('script')){
    url.searchParams.set('step',window.__FGO_PLAYER__?.getState()?.step||1)
    location.replace(url.href)
   }
  }catch(e){alert('修复失败 · '+e.message)}
  finally{fix.disabled=false;fix.textContent='修复立绘'}
 }
 document.body.append(fix)
})
const keys=['Enter','Escape','h','a','ArrowLeft','ArrowRight','m',null,'Home',null,null,null,'ArrowUp','ArrowDown','ArrowLeft','ArrowRight']
setInterval(()=>{
 const g=Array.from(navigator.getGamepads?.()||[]).find(Boolean)
 if(!g){previous=[];return}
 const now=g.buttons.map(b=>b.pressed)
 now.forEach((p,i)=>{if(p&&!previous[i]&&keys[i])window.dispatchEvent(new KeyboardEvent('keydown',{key:keys[i],cancelable:true}))})
 previous=now
},35)
})()
