const el=id=>document.getElementById(id)
const video=document.querySelector('#view video'), camera=el('camera')
const status=text=>el('eyeState').textContent=text
let model,stream,frame,previous,closedAt,threshold,baseline,samples,lastVideo
let start=null,next,ref,env=[],score=null,connected=false
const show=(id,text)=>el(id).textContent=text
function signal(text,warn=false){
  show('signal',text)
  el('signal').classList.toggle('warn',warn)
}
function clearScore(reason){
  score=null
  show('score','—')
  show('parts','정규화 점수 대기 중')
  show('delta','')
  signal(reason)
}
function reset(){
  start=ref=null
  env=[]
  show('progress','')
  clearScore('카메라 보정 후 첫 환경 데이터부터 함께 측정합니다.')
}
function average(rows,min){
  return [0,1,2].map(i=>{
    const a=rows.map(r=>r.values[i]).filter(Number.isFinite)
    return a.length>=min?a.reduce((x,y)=>x+y,0)/a.length:null
  })
}
function normalize(p,b,e,base){
  const scale=x=>100*Math.max(0,Math.min(1,x))
  const parts=[scale(p/30),scale((Math.abs(b/base.b-1)-.2)/.8),scale((1-e/base.e)/.3)]
  return {parts,total:parts[0]*.5+parts[1]*.3+parts[2]*.2}
}
function advise(now){
  if(!score)return
  const warn=Number(score.total.toFixed(1))>=60
  const limits=['lightLimit','tempLimit','rhLimit'].map(id=>el(id).valueAsNumber)
  const recent=env.filter(r=>now-r.now<=10000)
  const current=average(recent,3)
  const changes=[],missing=[],labels=[]
  ;['조도','온도','습도'].forEach((name,i)=>{
    if(!connected || !recent.length || now-recent.at(-1).now>5000 ||
       recent.at(-1).values[i]==null || current[i]==null || ref.env[i]==null || !(limits[i]>0)){
      missing.push(name)
      return
    }
    const diff=current[i]-ref.env[i]
    const label=name+' '+(diff>0?'+':'')+diff.toFixed(1)+[' ADC',' °C',' %p'][i]
    labels.push(label)
    if(Math.abs(diff)>=limits[i])changes.push(label)
  })
  show('delta','기준 대비 변화　'+labels.join(' · ')+(missing.length?'　판정 보류 '+missing.join(', '):''))
  if(!warn)return signal('WLC가 알림 기준 60점 미만입니다.')
  if(changes.length)return signal('WLC 60점 이상 · 변화를 확인하세요 — '+changes.join(' / '),true)
  if(missing.length)return signal('WLC 60점 이상 · 환경 판정 보류 — 센서 수신과 기준값을 확인하세요.',true)
  signal('환경 변화가 작습니다. 잠시 화면에서 시선을 떼고 눈을 천천히 깜빡여 주세요.',true)
}
window.addEventListener('environment',({detail:values})=>{
  connected=true
  const now=performance.now()
  if(!stream || !threshold)return
  if(start===null){
    if(previous==null || now-previous>250)return
    start=now
    next=start+60000
    previous=closedAt=null
    samples=[]
    clearScore('개인 기준 측정 중 · 평소처럼 자연스럽게 깜빡이세요.')
  }
  env.push({now,values})
  env=env.filter(r=>now-r.now<=60000)
  advise(now)
})
window.addEventListener('environment-off',()=>{connected=false;env=[];advise(performance.now())})
for(const input of document.querySelectorAll('#analysis input'))input.oninput=()=>advise(performance.now())
setInterval(()=>{
  if(start===null)return
  const now=performance.now()
  if(previous==null || now-previous>2000){
    clearScore('얼굴 관측 중단 · 다시 정면을 바라보세요.')
    next=Math.max(start+60000,now)
  }else advise(now)
},1000)
function evaluate(now,time,shut,count,weighted){
  const elapsed=Math.floor((now-start)/1000)
  show('progress','동시 측정 '+elapsed+'초 · '+(ref?'기준 '+ref.b.toFixed(1)+'회/분 · EAR '+ref.e.toFixed(3):'개인 기준 수집')+' · 다음 계산 '+Math.max(0,Math.ceil((next-now)/1000))+'초')
  if(now<next || elapsed<60)return
  next=now+10000
  if(time<51000)return clearScore('관측 시간 부족 · 최근 60초 중 51초 이상 얼굴이 보여야 합니다.')
  const b=count*60000/time
  const envBase=average(env.filter(r=>now-r.now<=60000),20)
  if(!ref){
    if(!count)return clearScore('깜빡임 기준 대기 · 자연스럽게 눈을 깜빡여 주세요.')
    ref={b,e:threshold/.7,env:envBase}
  }else{
    ref.env=ref.env.map((v,i)=>v??envBase[i])
  }
  score=normalize(100*shut/time,b,weighted/time,ref)
  show('score',score.total.toFixed(1))
  show('parts',score.parts.map((v,i)=>['눈 감김 ','깜빡임 ','EAR '][i]+v.toFixed(1)+' × '+[.5,.3,.2][i]).join('　'))
  advise(now)
}
function stop(message){
  reset()
  cancelAnimationFrame(frame)
  stream?.getTracks().forEach(t=>t.stop())
  stream=null
  video.srcObject=null
  video.hidden=true
  el('off').hidden=false
  camera.textContent='카메라 시작'
  for(const id of ['ear','blinks','closed'])el(id).textContent='—'
  status(message)
}
function measure(points,now){
  const dt=previous==null?0:now-previous
  if(!points || dt>250){
    previous=closedAt=null
    if(!threshold)baseline=[]
    if(!points){
      for(const id of ['ear','blinks','closed'])el(id).textContent='—'
      return status('얼굴을 찾는 중 · 카메라 정면을 바라보세요.')
    }
  }
  const gap=previous==null?0:dt
  previous=now
  const dist=(a,b)=>Math.hypot((points[a].x-points[b].x)*video.videoWidth,(points[a].y-points[b].y)*video.videoHeight)
  const ratio=(a,b,c,d,e,f)=>(dist(b,f)+dist(c,e))/(2*dist(a,d))
  const ear=(ratio(33,160,158,133,153,144)+ratio(362,385,387,263,373,380))/2
  if(!Number.isFinite(ear)||ear<=0 && !threshold)return measure(null,now)
  el('ear').textContent=ear.toFixed(3)
  if(!threshold){
    baseline.push({now,ear})
    const left=5000-(now-baseline[0].now)
    if(left>0)return status('눈을 자연스럽게 뜨고 정면을 보세요 · 기준 측정 '+Math.ceil(left/1000)+'초')
    baseline.sort((a,b)=>a.ear-b.ear)
    threshold=baseline[Math.floor(baseline.length/2)].ear*.7
  }
  if(start===null)return status('보정 완료 · USB를 연결하고 첫 환경 데이터 수신을 기다리세요.')
  const closed=ear<threshold
  let blink=0
  if(closed)closedAt??=now
  else if(closedAt!=null){
    const duration=now-closedAt
    blink=Number(duration>=60 && duration<=500)
    closedAt=null
  }
  samples.push({now,gap,closed,blink,ear})
  while(samples[0].now<=now-60000)samples.shift()
  let time=0,shut=0,count=0,weighted=0
  for(const s of samples){
    const span=Math.min(s.gap,s.now-now+60000)
    time+=span
    weighted+=span*s.ear
    if(s.closed)shut+=span
    count+=s.blink
  }
  el('blinks').textContent=count
  evaluate(now,time,shut,count,weighted)
  el('closed').textContent=time?(100*shut/time).toFixed(1)+'%':'—'
  status('측정 중 · 최근 60초 중 '+Math.floor(time/1000)+'초 관측')
}
function tick(){
  try{
    if(video.readyState>=2 && video.currentTime!==lastVideo){
      lastVideo=video.currentTime
      const now=performance.now()
      measure(model.detectForVideo(video,now).faceLandmarks[0],now)
    }
    frame=requestAnimationFrame(tick)
  }catch(e){stop('분석 중단 · '+e.message)}
}
camera.onclick=async()=>{
  if(stream)return stop('카메라가 꺼졌습니다.')
  camera.disabled=true
  try{
    status('안구 분석 모델 준비 중…')
    if(!model){
      const {FilesetResolver,FaceLandmarker}=await import('/vision.mjs')
      model=await FaceLandmarker.createFromOptions(await FilesetResolver.forVisionTasks('/wasm'),{
        baseOptions:{modelAssetPath:'/model.task'},runningMode:'VIDEO',numFaces:1})
    }
    status('브라우저에서 카메라 사용을 허용하세요.')
    stream=await navigator.mediaDevices.getUserMedia({video:{width:640,height:480},audio:false})
    stream.getVideoTracks()[0].onended=()=>stop('카메라 연결이 끊겼습니다.')
    video.srcObject=stream
    video.hidden=false
    el('off').hidden=true
    await video.play()
    previous=closedAt=threshold=lastVideo=null
    samples=[]
    baseline=[]
    camera.textContent='카메라 중지'
    tick()
  }catch(e){stop('카메라 시작 실패 · '+e.message)}
  finally{camera.disabled=false}
}
window.addEventListener('pagehide',()=>stop('카메라 대기 중'))
