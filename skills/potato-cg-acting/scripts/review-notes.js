// Inlined into the offline viewer by audit.py. Only explicit human actions record progress.
const first=rows[0].frame, last=rows.at(-1).frame
const key='potato-review/v1/'+data.review_id, shortId=data.review_id.slice(0,12)
const modes={before:'修前同格',single:'本格',prev:'前格疊看',next:'後格疊看',ref:'參考畫',diff:'參考差異'}
const rangesField=$('ranges'), remark=$('remark'), watched=$('watched')
const problems='請填 '+first+' 到 '+last+' 之間的格號，例如一個格號或兩格之間用橫線連接。'
let notes=[], covered=new Set(), draft=null, editing=-1, highlight=null
$('identity').textContent=[data.label,shortId].filter(Boolean).join(' · ')
$('identity').title=data.review_id
$('watched').placeholder=first+'–'+last
$('ranges').placeholder=first+'–'+last
function say(message=''){$('message').textContent=message}
function validFrame(value){return Number.isSafeInteger(value)&&value>=first&&value<=last}
function pack(ranges){
 const result=[]
 for(const [a,b] of ranges){
  if(!validFrame(a)||!validFrame(b)||b<a)throw Error(problems)
 }
 for(const [a,b] of ranges.slice().sort((a,b)=>a[0]-b[0])){
  const tail=result.at(-1)
  if(tail&&a<=tail[1]+1)tail[1]=Math.max(b,tail[1])
  else result.push([a,b])
 }
 return result
}
function parse(text){
 return pack(text.normalize('NFKC').trim().split(/[,、;]+/).map(part=>{
  const match=part.trim().match(/^(\d+)(?:\s*[-‐‑–—~至到]\s*(\d+))?$/)
  if(!match)throw Error(problems)
  return [+match[1],+(match[2]??match[1])]
 }))
}
function fmt(ranges){return ranges.map(([a,b])=>a===b?String(a):a+'–'+b).join('、')}
function includesFrame(ranges,n){return ranges.some(([a,b])=>n>=a&&n<=b)}
function forFrames(parts,fn){
 for(const [a,b] of parts)for(let n=a;n<=b;n++)fn(n)
}
function progress(){return pack([...covered].map(n=>[n,n]))}
function clock(n){
 const t=n-first, pad=v=>String(v).padStart(2,'0')
 return [Math.floor(t/(3600*data.fps)),Math.floor(t/(60*data.fps))%60,Math.floor(t/data.fps)%60,t%data.fps].map(pad).join(':')
}
function where(note){
 return '第 '+note.frame+' 格 · '+clock(note.frame)+' · '+modes[note.view]+
  (note.point?' · 位置 ('+note.point.join(', ')+')':'')
}
function drawPoint(){
 $('point')?.remove()
 const mark=draft||highlight
 if(!mark?.point||mark.frame!==visible?.frame)return
 const imageBox=$('cur').getBoundingClientRect(), box=frame.getBoundingClientRect()
 const circle=document.createElement('span')
 circle.id='point'
 circle.style.left=(imageBox.left-box.left+(mark.point[0]+.5)*imageBox.width/data.size[0])+'px'
 circle.style.top=(imageBox.top-box.top+(mark.point[1]+.5)*imageBox.height/data.size[1])+'px'
 frame.append(circle)
}
function freezeVisible(){
 if(!visible)return false
 // A requested seek may still be decoding. Pin the frame the person actually saw.
 stop()
 at.value=visible.i
 focusOn.value=visible.check
 $('zoom').value=visible.zoom
 $('view').value=visible.view
 return true
}
function startNote(point=null){
 if(!freezeVisible())return
 if(draft){
  if(draft.frame!==visible.frame){
   say('正在記第 '+draft.frame+' 格，請先儲存或取消。')
   return
  }
  if(point)draft.point=point
 }else{
  draft={frame:visible.frame,point,view:visible.view,check:visible.check}
  editing=-1; remark.value=''; rangesField.value=String(draft.frame)
 }
 openEditor()
}
function openEditor(){
 say(); highlight=null; $('fallback').hidden=true
 $('editor').hidden=false; $('mark').hidden=true
 $('pin').textContent=where(draft)
 drawPoint()
 remark.focus()
}
// Lock at pointer-down so a tap during playback cannot drift into the next exposure.
frame.addEventListener('pointerdown',event=>{
 if(event.isPrimary&&event.button===0)freezeVisible()
})
frame.addEventListener('click',event=>{
 if(!visible)return
 const box=$('cur').getBoundingClientRect()
 if(!box.width||!box.height)return
 const point=[(event.clientX-box.left)/box.width,(event.clientY-box.top)/box.height]
 startNote(point.map((f,i)=>Math.max(0,Math.min(data.size[i]-1,Math.floor(f*data.size[i])))))
})
$('mark').onclick=()=>startNote()
function cancelNote(){
 draft=null; editing=-1; highlight=null
 $('editor').hidden=true; $('mark').hidden=false
 remark.value=''; rangesField.value=''
 say(); drawPoint()
}
$('cancel').onclick=cancelNote
$('save').onclick=()=>{
 if(!draft)return
 let spans
 try{spans=parse(rangesField.value)}catch{say(problems);rangesField.focus();return}
 if(!includesFrame(spans,draft.frame)){say('請把標記的第 '+draft.frame+' 格也包含在範圍裡。');return}
 if(!remark.value.trim()){say('寫一句你看到的情況就好。');remark.focus();return}
 const entry={...draft,ranges:spans,text:remark.value}
 if(editing>=0)notes[editing]=entry
 else notes.push(entry)
 cancelNote(); commit()
 say('已記下第 '+fmt(spans)+' 格。尚未傳送。')
}
function jump(note){
 stop()
 highlight=note
 focusOn.value=''
 $('view').value='single'
 $('zoom').value='fit'
 at.value=note.frame-first
 port.scrollLeft=0; port.scrollTop=0
 draw().then(()=>frame.scrollIntoView({block:'nearest'}))
}
function button(name,callback){
 const node=document.createElement('button')
 node.textContent=name;node.onclick=callback
 return node
}
function refresh(){
 $('count').textContent='本人看過 '+covered.size+' / '+rows.length+' 格'
 $('coverage').textContent=covered.size?'已看 '+fmt(progress()):'尚未登記'
 $('resume').disabled=covered.size===rows.length
 $('copy').disabled=!notes.length
 $('export').disabled=!notes.length&&!covered.size
 $('items').replaceChildren()
 notes.forEach((note,i)=>{
  const group=document.createElement('article'), text=document.createElement('p'), actions=document.createElement('div')
  text.textContent=note.text
  group.append(button('回到第 '+note.frame+' 格',()=>jump(note)))
  const small=document.createElement('small')
  small.textContent=fmt(note.ranges)+' · '+modes[note.view]+(note.point?' · ('+note.point.join(', ')+')':'')
  group.append(small,text)
  actions.className='row'
  const edit=button('修改',()=>{
   if(draft){say('請先儲存或取消目前的筆記。');return}
   draft={...note}; editing=i; rangesField.value=fmt(note.ranges);remark.value=note.text
   jump(note);openEditor()
  })
  const remove=button('移除',()=>{
   if(draft){say('請先儲存或取消目前的筆記。');return}
   if(confirm('移除第 '+fmt(note.ranges)+' 格的這則筆記？')){
    notes.splice(i,1); highlight=null; drawPoint();commit();say('已移除。')
   }
  })
  actions.append(edit,remove);group.append(actions);$('items').append(group)
 })
}
function record(){
 return {schema:'potato-human-review/1',review_id:data.review_id,label:data.label,
  size:data.size,fps:data.fps,frames:[first,last],seen:progress(),notes}
}
function commit(){
 $('fallback').hidden=true
 refresh()
 try{
  localStorage.setItem(key,JSON.stringify(record()))
  $('storage').textContent='已存於本機瀏覽器。離開前建議匯出備份。'
 }catch{
  $('storage').textContent='目前只保留在此頁，關閉或重新整理前請先匯出 JSON。'
 }
}
function updateProgress(add){
 let parts
 try{parts=parse(watched.value)}catch{say(problems);watched.focus();return}
 forFrames(parts,n=>add?covered.add(n):covered.delete(n))
 watched.value=''; commit();say('已更新續看進度。')
}
$('seen').onclick=()=>updateProgress(true)
$('undoSeen').onclick=()=>updateProgress(false)
$('resume').onclick=()=>{
 const target=rows.find(row=>!covered.has(row.frame))
 if(target){highlight=null;jump({frame:target.frame})}
}
function report(){
 const title=['人工審片',data.label,shortId,data.size.join('×'),data.fps+' fps','首格 '+first].filter(Boolean).join(' · ')
 return [title,...notes.map(note=>'第 '+fmt(note.ranges)+' 格（'+where(note)+'）\n'+note.text)].join('\n\n')
}
function stopIfDraft(){
 if(!draft)return false
 say('有尚未儲存的筆記，請先儲存或取消。')
 return true
}
$('copy').onclick=async()=>{
 if(stopIfDraft())return
 const text=report()
 try{await navigator.clipboard.writeText(text);say('已複製。貼回對話後，助理才能收到。')}
 catch{
  const box=$('fallback');box.hidden=false;box.value=text;box.focus();box.select()
  say('請手動複製選取的文字，貼回對話。')
 }
}
$('export').onclick=()=>{
 if(stopIfDraft())return
 const file=new Blob([JSON.stringify(record(),null,2)+'\n'],{type:'application/json'})
 const anchor=document.createElement('a')
 anchor.href=URL.createObjectURL(file);anchor.download='review-'+shortId+'.json'
 document.body.append(anchor);anchor.click();anchor.remove()
 setTimeout(()=>URL.revokeObjectURL(anchor.href),30000)
 say('請確認 JSON 已下載。檔案不含畫面，尚未傳送。')
}
function validatedRanges(list){
 if(!Array.isArray(list)||list.some(x=>!Array.isArray(x)||x.length!==2))throw Error()
 return pack(list)
}
function validatedNote(entry){
 const {frame:n,point,view,check,text}=entry, spans=validatedRanges(entry.ranges)
 if(!validFrame(n)||!includesFrame(spans,n)||typeof view!=='string'||!Object.hasOwn(modes,view)||
    (view==='before'&&!rows[n-first].before)||(view==='prev'&&n===first)||(view==='next'&&n===last)||
    (['ref','diff'].includes(view)&&!rows[n-first].checks.some(c=>c.id===check&&c.reference))||
    (check!==''&&!data.checks.some(rule=>rule.id===check))||
    typeof text!=='string'||!text.trim()||text.length>2400||fmt(spans).length>1500||
    (point!==null&&(!Array.isArray(point)||point.length!==2||
      point.some((x,i)=>!Number.isSafeInteger(x)||x<0||x>=data.size[i]))))throw Error()
 return {frame:n,point,view,check,ranges:spans,text}
}
function absorb(content){
 const obj=JSON.parse(content)
 if(obj.schema!=='potato-human-review/1'||obj.review_id!==data.review_id||obj.label!==data.label||
    obj.fps!==data.fps||JSON.stringify(obj.frames)!==JSON.stringify([first,last])||
    JSON.stringify(obj.size)!==JSON.stringify(data.size)||!Array.isArray(obj.notes))throw Error()
 // Validate the entire input before changing any progress or notes. Never load approval fields.
 const incoming=obj.notes.map(validatedNote), seen=validatedRanges(obj.seen)
 const existing=new Set(notes.map(n=>JSON.stringify(n)))
 forFrames(seen,n=>covered.add(n))
 for(const note of incoming){
  const s=JSON.stringify(note)
  if(!existing.has(s)){notes.push(note); existing.add(s)}
 }
}
$('restore').onclick=()=>{if(!stopIfDraft())$('load').click()}
$('load').onchange=async()=>{
 const file=$('load').files[0];$('load').value=''
 if(!file)return
 try{
  const contents=await file.text()
  if(stopIfDraft())return
  absorb(contents);commit();say('已合併本版的審片筆記和續看進度。')
 }catch{say('無法匯入。請使用本版本匯出的有效 JSON，原筆記保持不變。')}
}
try{
 const value=localStorage.getItem(key)
 if(value){absorb(value);$('storage').textContent='已讀取本機筆記。請定期匯出備份。'}
 else $('storage').textContent='本機筆記不會自動傳送，請定期匯出備份。'
}catch{$('storage').textContent='無法讀取本機筆記，請保留匯出檔。'}
refresh()
