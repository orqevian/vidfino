(async()=>{
const frames=async n=>{for(let i=0;i<n;i++)await new Promise(requestAnimationFrame)};
const host=document.querySelector('gd-media-button');
const a=document.querySelector('#a');
const rect=a.getBoundingClientRect();
const hover=()=>document.dispatchEvent(new MouseEvent('mousemove',{clientX:rect.left+100,clientY:rect.top+100,bubbles:true}));
hover();await frames(4);
const hoverPausedWhileOtherPlaying=host.style.opacity;
states.a=false;states.b=true;hover();await frames(4);
const shownBeforeSwitch=host.style.opacity;
const positionedAt={left:host.style.left,top:host.style.top};
states.a=true;states.b=false;
host.shadowRoot.querySelector('.main').click();await frames(4);
const dispatchedAfterSwitch=sent.at(-1)?.selection?.url;
states.a=false;states.b=true;
for(let i=0;i<100;i++){const v=document.createElement('video');document.querySelector('#extra').append(v)}
rectReads=0;const started=performance.now();
for(let i=0;i<30;i++){hover();await frames(1)}await frames(3);
const stable={mouseFrames:30,totalVideos:102,rectReads,elapsedMs:Math.round(performance.now()-started)};
const bRect=document.querySelector('#b').getBoundingClientRect();
rectReads=0;
for(let i=0;i<30;i++){
 const r=i%2===0?bRect:rect;
 document.dispatchEvent(new MouseEvent('mousemove',{clientX:r.left+100,clientY:r.top+100,bubbles:true}));
 await frames(1);
}await frames(3);
const switchingRectReads=rectReads;
return {hoverPausedWhileOtherPlaying,shownBeforeSwitch,positionedAt,dispatchedAfterSwitch,performance:stable,switchingRectReads,overlayOutsideFullscreenContainer:!document.querySelector('.videos').contains(host)};
})()
