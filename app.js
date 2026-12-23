const $=id=>document.getElementById(id),msg=t=>$('msg').textContent=t
let state,screen='home',parentView,lines=[],idx=0,current,prev=[],busy=false
async function api(op,args={}){
 const r=await fetch('/api',{method:'POST',body:JSON.stringify({op,...args})})
 const o=await r.json();if(!r.ok)throw Error(o.error);return o
}
async function run(fn){try{await fn()}catch(e){msg('操作失败 · '+e.message.slice(0,100))}}
function btn(label,fn,sub='',area='list'){
 const b=document.createElement('button');b.textContent=label
 if(sub){const t=document.createElement('small');t.textContent=sub;b.append(t)}
 b.onclick=()=>run(fn);$(area).append(b);return b
}
function view(title,tag,back=home){
 screen='menu';parentView=back;$('title').textContent=title;$('tag').textContent=tag;$('list').replaceChildren()
 document.querySelector('section').scrollTop=0
}
function focus(n=0){const a=$('list').children;(a[n]||a[0]||$('nav').firstChild).focus()}
async function refresh(){
 state=await api('home');$('engine').textContent=state.player?'演出已接入':'内置图文已就绪'
}
async function home(){
 $('reader').hidden=true;await refresh()
 view('离线书库','ON DEVICE　 /　 '+state.books.length+' 节',()=>{});screen='home'
 if(!state.books.length)btn('联网同步国服目录',sync,'首次使用 · 选择主线或活动，进入章节后同步本章')
 state.books.forEach(({id,title,status,pos},n)=>btn(title,()=>detail(id,title,home),[id,status,pos.mode?(pos.mode==='stage'?'演出 · 第 '+pos.stage+' 步':'文本 · 第 '+(pos.text+1)+' 页'):'未读'].join('　 /　 ')))
 if(!busy)msg('阅读时只访问本机 · 下载需联网')
 focus()
}
async function sync(){msg('正在获取国服目录…');state.wars=await api('sync');msg('已保存 '+state.wars.length+' 项');catalog(0)}
function catalog(kind,n=0){
 view(['主线剧情','活动剧情','其他篇章'][kind],'CN　 /　 CHAPTERS')
 if(!state.wars.length)btn('联网同步目录',sync)
 state.wars.filter(w=>(w.flags?.includes('mainScenario')?0:w.eventId?1:2)===kind).forEach((w,j)=>btn((w.longName||w.name||w.eventName||w.id+'').replaceAll('\n','　'),()=>chapter(w,()=>catalog(kind,j)),w.eventName||''))
 focus(n)
}
async function chapter(w,back,online=false,n=0){
 view(w.longName||w.name||String(w.id),'WAR　 /　 '+w.id,back)
 btn('同步本章',()=>chapter(w,back,true),'联网更新分节目录')
 focus()
 if(online)msg('正在同步…')
 const data=await api('list',{id:w.id,online})
 const ids=Object.keys(data)
 if(!ids.length){msg('此章节未列出可读脚本');return}
 btn('下载整章文本',()=>queue(ids,false),ids.length+' 节')
 btn('下载整章及演出资源',()=>queue(ids,true),'可能占用数 GB · 下一步确认')
 const go=j=>chapter(w,back,false,j)
 Object.entries(data).forEach(([id,t],j)=>btn(t,()=>detail(id,t,()=>go(j+3)),id+'　'+(state.books.find(b=>b.id===id)?.status||'')))
 if(!busy)msg('共 '+ids.length+' 节')
 focus(n)
}
async function queue(ids,full){
 if(busy){msg('已有下载任务，请等待完成');return}
 if(ids.length>1&&full&&!confirm('下载 '+ids.length+' 节及资源？请预留磁盘空间并保持程序开启。'))return
 busy=true;let bad=0,miss=0
 try{
  for(const [n,id] of ids.entries()){
   msg('正在下载 '+(n+1)+' / '+ids.length+'　'+id)
   try{const b=await api('download',{id,full});miss+=b.failed?.length||0}
   catch(e){bad++;if(ids.length===1)throw e}
  }
  await refresh();msg('已保存 '+(ids.length-bad)+' 节 · 失败 '+bad+' 节 · 缺失候选资源 '+miss)
 }finally{busy=false}
}
async function detail(id,t,back){
 await refresh();const b=state.books.find(x=>x.id===id)
 view(t,'SCRIPT　 /　 '+id,back)
 if(b){
  if(state.player&&b.status!=='文本')btn('演出阅读',()=>stage(id,b.pos.stage||1),b.status+'　·　从第 '+(b.pos.stage||1)+' 步开始')
  if(state.player&&b.status==='文本')btn('下载演出资源并播放',async()=>{if(!busy){await queue([id],true);stage(id,b.pos.stage||1)}},'首次联网 · 后续离线')
  if(b.status!=="文本")btn("图文阅读",()=>read(id,t,back,true),"内置 · 本地背景与静态立绘 · 与文字共享进度")
  btn('文字阅读',()=>read(id,t,back),'从第 '+((b.pos.text||0)+1)+' 页开始 · 分支依次显示')
  btn('检查并修复立绘',async()=>{
   if(busy)return
   busy=true;msg('正在检查本节立绘，缺失文件将联网补齐…')
   try{
    const r=await api('repair',{id})
    await detail(id,t,back)
    msg(r.missing.length?'仍缺立绘 ID '+r.missing.join('、'):'已检查 '+r.count+' 组立绘 · 可重新进入演出')
   }finally{busy=false}
  },'联网补齐缺失或损坏的图片 · 不重置进度')
  if(b.pos.stage&&state.player)btn('从头播放',()=>stage(id,1))
 }
 const get=async full=>{if(!busy){await queue([id],full);await detail(id,t,back)}}
 btn(b?'补齐演出资源':'下载文本与演出资源',()=>get(true),'联网 · 复用已保存文件')
 if(!b)btn('仅下载文本',()=>get(false))
 btn('返回',back);focus()
}
function stage(id,step){location.assign('/?region=CN&script='+id+'&step='+step)}
// Snapshot static scene cues at each text break so back/restore need no replay.
function artwork(){
 const cast=new Map(), visible=new Map()
 let background=''
 return part=>{
  for(const match of part.matchAll(/\[([^\]]+)\]/g)){
   const [cmd,x,y]=match[1].replaceAll('"','').split(/\s+/)
   if(cmd==='scene'||cmd==='sceneSet'){
    const id=(cmd==='scene'?x:y)?.replace(/^back/,'')
    background=/^\d+$/.test(id)?'Back/back'+id+'.png':''
   }
   if(cmd==='charaSet'){visible.delete(x);cast.set(x,y)}
   if(cmd==='charaFadein'&&/^\d+$/.test(cast.get(x)))visible.set(x,cast.get(x))
   if(cmd==='charaFadeout')visible.delete(x)
   if(cmd==='charaFadeoutAll'||cmd==='charaClear')visible.clear()
  }
  return {background,figures:[...visible.values()].slice(-3)}
 }
}
function renderArt(scene){
 const art=$('art')
 $('reader').classList.toggle('illustrated',!!scene)
 const key=JSON.stringify(scene)
 if(art.dataset.key===key)return
 art.dataset.key=key
 art.replaceChildren()
 if(!scene)return
 const url=file=>'/cache?id='+current.id+'&url='+encodeURIComponent('https://static.atlasacademy.io/CN/'+file)
 function picture(file,kind,fallback){
  const img=new Image()
  img.className=kind
  img.onerror=()=>{
   if(fallback){img.src=url(fallback);fallback=null}
   else img.remove()
  }
  img.src=url(file)
  art.append(img)
 }
 if(scene.background)picture(scene.background,'landscape')
 for(const id of scene.figures){
  const base='CharaFigure/'+id+'/'+id
  picture(base+'_merged.png','portrait',base+'.png')
 }
}
function parseText(txt){
 const snapshot=artwork()
 let who='',out=[]
 for(let l of txt.split(/\r?\n/)){
  l=l.trim()
  if(!l||/^(＄|\/\/|#)/.test(l))continue
  if(l.startsWith('＠')){who=l.slice(1).replace(/^[A-Za-z0-9]+[：:]/,'').replace(/\[.*?\]/g,'');continue}
  if(l==='？！'){who='';continue}
  if(l.startsWith('？'))who='选项'
  for(let part of l.split(/\[(?:k|q)\]/)){
   const scene=snapshot(part)
   const s=part.replaceAll('[r]','\n').replaceAll('[%1]','御主').replace(/\[.*?\]/g,'').trim()
   for(const chunk of s.match(/[\s\S]{1,58}/gu)||[])out.push([who,chunk,scene])
  }
 }
 return out
}
async function read(id,t,back,illustrated=false){
 const {txt,pos}=await api('read',{id});lines=parseText(txt)
 if(!lines.length)throw Error('没有可显示的文本')
 screen='read';current={id,t,illustrated};parentView=()=>detail(id,t,back);$('reader').hidden=false
 page(pos.text||0)
}
function page(i){
 idx=Math.max(0,Math.min(lines.length-1,i))
 renderArt(current.illustrated?lines[idx][2]:null)
 $('caption').textContent=current.t+'　/　'+(idx+1)+' · '+lines.length
 ;[$('speaker').textContent,$('line').textContent]=lines[idx]
 $('next').textContent=idx+1===lines.length?'读完　✓':'下一页　›'
 run(()=>api('save',{id:current.id,mode:'text',step:idx}))
}
function leave(){renderArt(null);$('reader').hidden=true;run(parentView)}
$('back').onclick=leave
$('prev').onclick=()=>page(idx-1)
$('next').onclick=$('line').onclick=()=>idx===lines.length-1?leave():page(idx+1)
$('font').onclick=()=>{$('line').style.fontSize=$('line').style.fontSize==='1.2em'?'1.55em':'1.2em'}
$('quit').onclick=async()=>{if(!busy||confirm('下载尚未结束，仍要退出？')){await api('quit');window.close();msg('已停止，可关闭此窗口')}}
;['离线书库','主线剧情','活动剧情','其他篇章','同步目录','全局索引','退出程序'].forEach((t,i)=>btn(t,[home,()=>catalog(0),()=>catalog(1),()=>catalog(2),sync,async()=>{msg('正在联网下载全局资源索引…');msg('已保存全局索引 '+Math.ceil(await api('manifest')/1048576)+' MB')},()=>$('quit').click()][i],'','nav'))
function input(k){
 if(['Escape','Backspace','Home'].includes(k))return leave()
 if(screen==='read'){
  if(['Enter','ArrowRight',' '].includes(k))$('next').click()
  if(k==='ArrowLeft')$('prev').click()
  if(k==="x"||k==="h")$('font').click()
  return
 }
 let b=document.activeElement
 if(k==='Enter'||k===' ')return b.click()
 if(k==='ArrowLeft')return $('nav').firstChild.focus()
 if(k==='ArrowRight')return focus()
 if(k==='ArrowUp'||k==='ArrowDown')(k==='ArrowUp'?b.previousElementSibling:b.nextElementSibling)?.focus()
}
addEventListener('keydown',e=>{
 if(['Enter',' ','ArrowUp','ArrowDown','ArrowLeft','ArrowRight','Escape','Backspace','Home',"x","h"].includes(e.key)){
  e.preventDefault();if(!e.repeat||e.key.startsWith('Arrow'))input(e.key)
 }
})
setInterval(()=>{
 const g=Array.from(navigator.getGamepads?.()||[]).find(Boolean)
 if(!g){prev=[];return}
 const now=g.buttons.map(b=>b.pressed)
 now.forEach((v,i)=>{if(v&&!prev[i])input(['Enter','Escape','x',null,'ArrowLeft','ArrowRight',null,null,'Home',null,null,null,'ArrowUp','ArrowDown','ArrowLeft','ArrowRight'][i])})
 prev=now
},40)
run(home)
