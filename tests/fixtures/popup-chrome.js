// Local presentation fixture only. Never injected into the user's extension.
const params = new URLSearchParams(location.search);
const values = {gd4bThemePreference: params.get('theme') || 'light'};
window.commands = [];
window.popupState = {
 connectionState: params.get('state') || 'connected', connectionMessage: '', desktopVersion: '1.0.4',
 token: '', serverUrl: 'ws://127.0.0.1:14370', shouldTakeDownloads: true, isMediaButtonEnabled: true,
 tasks: params.get('empty') === '1' ? [] : [
 {taskId:'fixture-1',name:'Morrow-Video-1080p.mp4',status:'running',progress:42,receivedBytes:44040192,fileSize:104857600,speed:2621440,createdAt:2,canPause:true,canOpenFile:false,canOpenFolder:true,shouldOpenWhenDone:false,fileExt:'mp4',packName:'Video'},
 {taskId:'fixture-2',name:'Tai-lieu-du-an.pdf',status:'completed',progress:100,receivedBytes:1200000,fileSize:1200000,speed:0,createdAt:1,canPause:false,canOpenFile:true,canOpenFolder:true,shouldOpenWhenDone:false,fileExt:'pdf',packName:'HTTP'}],
 taskCounters:{total:2,active:1,completed:1},resourceState:'ready',resourceStateMessage:'',
 currentResources:[],otherResources:[],tabId:7,activePageDomain:'youtube.com',
 featureStates:{recorder:false,webrtc:false,recorder2:false,mobileUserAgent:false,search:false,catch:false},
 mediaItems:[],mediaPlaybackState:{isAvailable:false,message:'',tabId:null,mediaIndex:-1,currentTime:0,duration:0,progress:0,volume:1,isPaused:true,shouldLoop:false,isMuted:false,speed:1},pendingTaskCount:0,
};
const storage = {
 get: async function(defaults, callback) {
  const result = {...(typeof defaults === 'object' ? defaults : {}), ...values};
  callback?.(result);return result;
 },
 set: async function(next){Object.assign(values,next)},
};
window.chrome = {
 i18n:{getMessage(key, args=[]){let text=window.fixtureMessages[key]?.message || key; if(!Array.isArray(args))args=[args];args.forEach((v,i)=>{text=text.replaceAll('$'+(i+1),v)});return text}, getUILanguage:()=> 'vi'},
 runtime:{id:'fixture',lastError:null,getManifest:()=>({version:'2.3.8'}),onMessage:{addListener:()=>{},removeListener:()=>{}},
  sendMessage(message, callback){commands.push(message);let result={ok:true};
   if(message.type==='popup_mounted')result={autoLaunch:false};
   else if(message.type==='popup_request_pairing'){popupState.connectionState='connected';}
   else if(message.type==='popup_task_action'){
    const task=popupState.tasks.find(t=>t.taskId===message.taskId);
    if(task && message.action==='toggle_pause')task.status=task.status==='paused'?'running':'paused';
   }
   else {
    if(message.type==='popup_set_media_button')popupState.isMediaButtonEnabled=message.enabled;
    if(message.type==='popup_set_take_downloads')popupState.shouldTakeDownloads=message.enabled;
    result={...popupState};
   }
   callback?.(result);return Promise.resolve(result);
  }},
 storage:{local:storage,session:storage,onChanged:{addListener:()=>{},removeListener:()=>{}}},
 management:{getSelf:callback=>callback({installType:'development'})},
 tabs:{query:async()=>[{id:7,url:'https://youtube.com/watch?v=fixture'}]},
 scripting:{executeScript:async()=>[{result:[]}]},
 declarativeNetRequest:{updateSessionRules:async()=>{}},
};
