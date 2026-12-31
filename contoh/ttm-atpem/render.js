const {chromium}=require('playwright');
const path=require('path');
(async()=>{
  const b=await chromium.launch({args:['--allow-file-access-from-files']});
  const mode=process.argv[2];
  const times=mode==='still'?process.argv.slice(3).map(Number):null;
  require('fs').mkdirSync(path.join(__dirname,'keluar/frame'),{recursive:true});
  const open=async()=>{const p=await b.newPage({viewport:{width:1080,height:1920}});
    p.on('pageerror',e=>{console.error(e.message);process.exit(1)});
    await p.goto('file://'+path.join(__dirname,'index.html'));await p.evaluate(()=>window.ready);return p};
  if(times){const p=await open();for(const t of times){await p.evaluate(t=>render(t),t);
      await p.screenshot({path:`${__dirname}/keluar/frame/still_${String(Math.round(t*10)).padStart(4,'0')}.jpg`,quality:88,type:'jpeg'})}}
  else{const N=44*30,W=4;await Promise.all([...Array(W)].map(async(_,w)=>{const p=await open();
      for(let i=w;i<N;i+=W){await p.evaluate(t=>render(t),i/30);
        await p.screenshot({path:`${__dirname}/keluar/frame/${String(i).padStart(5,'0')}.jpg`,quality:95,type:'jpeg'})}}))}
  await b.close();
})();
