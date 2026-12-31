/* TTM ATPEM v3: huruf -> kolase -> infografis -> kolase -> huruf. Semua waktu = detik VO baru. */
const DUR=44;
const cl=x=>Math.max(0,Math.min(1,x)),io=x=>{x=cl(x);return x*x*(3-2*x)},out=x=>1-Math.pow(1-cl(x),3);
const back=x=>{x=cl(x);const c=1.8;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
const root=document.getElementById('root'),ANIM=[];
const mk=(host,cls,css='',html='')=>{const d=document.createElement('div');d.className=cls;d.style.cssText=css;d.innerHTML=html;host.appendChild(d);return d};
// datang dari keadaan "dari" pada detik a
const masuk=(el,a,{x=0,y=0,r=0,s=1,d=.42,rot=0,float=0,ease=back}={})=>{ANIM.push(t=>{const p=cl((t-a)/d),k=1-ease(p);
  el.style.opacity=cl(p*3);el.style.transform=`translate(${x*k}px,${y*k+float*Math.sin((t-a)*2.1)}px) rotate(${rot+r*k}deg) scale(${1+(s-1)*k})`});return el};

/* ---------- adegan & layer ---------- */
const P={bg:[-1,.4],mid:[0,1],fg:[1,1.9]};
const SEC=[];
function adegan(a,b,cls,cam){const s=mk(root,'sec');const L={};for(const n in P)L[n]=mk(s,'ly');
  if(cls)mk(L.bg,'full '+cls);const o={a,b,s,cam,...L};SEC.push(o);return o}

/* ---------- alat style ---------- */
// huruf: kata diregang pas ke kotak w x h
function H(host,kata,x,y,w,h,t,{kuning=0,jatuh=0,hit=[]}={}){
  const q=mk(host,'H'+(kuning?' k':''),`left:${x}px;top:${y}px;font-size:${h/.875}px`);
  const cs=[...kata].map(c=>{const i=document.createElement('i');i.textContent=c===' '?'\u00a0':c;q.appendChild(i);return i});
  q._w=w;q._h=h;
  ANIM.push(v=>{cs.forEach((c,i)=>{const m=t-.09+i*.022,p=cl((v-m)/(jatuh?.3:.38));
    let tr='';if(jatuh){tr=`translateY(${-2000*(1-p*p)}px) rotate(${(i%2?1:-1)*12*(1-p)}deg)`;}else tr=`scaleY(${back(p)})`;
    c.style.opacity=v<m?0:cl(.25+p*2);
    // hantaman: huruf merunduk lalu memantul
    let sy=1,dy=0,rz=0;for(const th of hit){const e=v-th;if(e>0&&e<.7){const k=Math.exp(-e*7)*Math.cos(e*18),n=cs.length,a=(i-(n-1)/2)/n;sy-=.14*k;dy+=18*k;rz+=a*14*k}}
    c.style.transform=tr+` translateY(${dy}px) rotate(${rz}deg) scaleY(${sy})`})});
  return q}
const buku=(host,x,y,w,warna,rot=0)=>mk(host,'a',`left:${x}px;top:${y}px`,`<div class="buku" style="position:relative;width:${w}px;height:${w*.24}px;transform:rotate(${rot}deg);background:linear-gradient(180deg,rgba(255,255,255,.35),transparent 35%,rgba(0,0,0,.38)),${warna}"><b style="left:40px"></b><b style="left:62px"></b><s></s></div>`);
const banting=(host,x,y,w,warna,rot,t,dari={y:-1700,r:-40})=>{const b=buku(host,x,y,w,warna,rot);ANIM.push(v=>{const p=cl((v-t+.24)/.24),k=1-p*p,q=Math.max(0,v-t),sq=q<.5?Math.exp(-q*9)*Math.cos(q*22):0;
  b.style.opacity=v<t-.24?0:1;b.style.transform=`translate(${(dari.x||0)*k}px,${(dari.y||0)*k}px) rotate(${(dari.r||0)*k}deg) scale(${1+.06*sq},${v<t?1:1-.1*sq})`});return b};
// kolase
const cetak=(host,src,x,y,w,h,pos='50% 45%')=>mk(host,'cetak',`left:${x}px;top:${y}px;width:${w}px;height:${h}px`,`<div class="f"><img src="${src}" style="object-position:${pos}"></div>`);
const selotip=(host,x,y,r)=>mk(host,'selotip',`left:${x}px;top:${y}px;rotate:${r}deg`);
const teks=(host,cls,isi,y,size,warna='',extra='')=>mk(host,'c '+cls,`top:${y}px;font-size:${size}px;${warna?'color:'+warna+';':''}${extra}`,isi);
function coret(host,x,y,w,h,d,t,warna='#0b57d0',tebal=14){const q=mk(host,'a',`left:${x}px;top:${y}px`,`<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" style="overflow:visible"><path d="${d}" pathLength="1" fill="none" stroke="${warna}" stroke-width="${tebal}" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="1 1"/></svg>`);
  const p=q.querySelector('path');ANIM.push(v=>{const k=out((v-t)/.45);p.style.strokeDashoffset=1-k;q.style.opacity=v<t?0:1});return q}
const serpih=(host,x,y,w,h,warna,r)=>mk(host,'a',`left:${x}px;top:${y}px;width:${w}px;height:${h}px;background:url(aset/kertas.png) 0 0/500px,${warna};background-blend-mode:multiply;rotate:${r}deg;clip-path:polygon(0 12%,30% 0,100% 8%,92% 55%,100% 92%,55% 100%,6% 90%)`);

/* =============== 1. HURUF: hook =============== */
{const S=adegan(0,4.74,'birub',[[0,540,800,1.1,-1],[1.4,540,860,1.02,0],[1.72,540,900,1.07,.6],[2.3,540,890,1.02,0],[3.0,540,860,1.05,-.5],[3.85,540,900,1.1,.5],[4.74,540,900,1.16,0]]);
 mk(S.bg,'full jendela');
 const A=mk(S.mid,'a','left:0;top:0'),B=mk(S.mid,'a','left:0;top:0');
 H(A,'BELAJAR',70,190,940,300,-.6,{hit:[1.6]});H(A,'SENDIRI?',70,540,940,300,.2,{hit:[1.6]});
 mk(A,'sub','left:80px;top:890px','kadang terasa');masuk(A.lastChild,.66,{x:-200});
 H(A,'BERAT',70,990,940,480,1.38,{kuning:1,jatuh:1,hit:[1.72]});
 banting(A,640,830,400,'#ffd21f',-14,1.72);
 mk(B,'sub','left:80px;top:210px','apalagi kalau');masuk(B.lastChild,2.22,{x:-200});
 H(B,'MATERINYA',70,330,940,300,2.9,{hit:[3.5]});H(B,'SULIT',70,690,940,380,3.4,{kuning:1,hit:[3.5,3.95]});
 H(B,'DIPAHAMI',70,1120,940,300,3.84,{hit:[3.95]});
 banting(B,-30,590,440,'#f4f7ff',12,3.5,{x:-900,y:-600,r:-60});banting(B,690,1020,430,'#2c6ee0',-18,3.95,{x:900,y:-400,r:70});
 ANIM.push(t=>{const p=io((t-2.18)/.22);A.style.transform=`translateY(${-2100*p}px) scaleY(${1+.25*p*(1-p)*4})`;A.style.display=t<2.45?'block':'none';B.style.display=t>=2.18?'block':'none';B.style.transform=`translateY(${1700*(1-p)}px)`});
 buku(S.fg,-250,1620,520,'#ffd21f',-20);buku(S.fg,840,80,420,'#2c6ee0',28);buku(S.fg,890,1760,380,'#f4f7ff',14);
}

/* =============== 2. KOLASE: gedung =============== */
{const S=adegan(4.74,7.6,'kertas',[[4.74,540,940,1.0,0],[5.7,520,860,1.08,-1],[6.6,540,900,1.02,0],[7.6,560,870,1.09,.8]]);
 serpih(S.bg,-60,60,520,420,'#1d5fc4',-12);serpih(S.bg,760,1240,460,520,'#ffcf2e',14);
 const lg=mk(S.mid,'a','left:470px;top:110px','<img src="aset/logo_biru.png" style="width:140px">');masuk(lg,4.8,{y:-80});
 const g=cetak(S.mid,'aset/gedung.jpg',70,330,940,790,'33% 30%');masuk(g,4.8,{y:-1400,r:-14,rot:-2,d:.5});
 masuk(selotip(S.mid,40,330,0),5.2,{s:1.8,rot:-38});masuk(selotip(S.mid,830,320,0),5.3,{s:1.8,rot:36});
 const a=teks(S.mid,'corm','Di sinilah',1140,92);masuk(a,4.95,{x:-160,rot:-2});
 const b=teks(S.mid,'tebal','TTM ATPEM',1250,146,'#0b57d0');masuk(b,5.66,{s:1.7});
 const c=teks(S.mid,'corm','membantu.',1410,104,'#c2410c');masuk(c,6.6,{x:200,rot:1.5});
 coret(S.mid,230,1400,620,40,'M5 25 C160 5 380 38 610 12',6.0,'#ffb400',16);
 serpih(S.fg,-170,1400,360,300,'#0b57d0',22);serpih(S.fg,930,240,300,260,'#ffcf2e',-18);
}

/* =============== 3. KOLASE: definisi =============== */
{const S=adegan(7.6,15.74,'kertas',[[7.6,540,520,1.18,-.8],[8.9,540,560,1.12,0],[11.5,540,640,1.11,.5],[12.4,540,700,1.08,0],[13.4,540,950,1.04,-.4],[14.6,525,990,1.06,.4],[15.74,540,975,1.03,0]]);
 serpih(S.bg,700,-40,500,430,'#1d5fc4',16);serpih(S.bg,-120,900,420,520,'#ffcf2e',-9);
 const a=teks(S.mid,'corm','TTM ATPEM itu…',180,100);masuk(a,7.66,{x:-200,rot:-2});
 [['Tutorial',8.98,90,330,-2,'#1d1a2e'],['Tatap Muka',9.5,210,470,1.6,'#1d1a2e'],['Atas Permintaan',10.94,80,610,-1.2,'#0b57d0'],['Mahasiswa',11.42,330,750,2.2,'#0b57d0']].forEach(([k,t,x,y,r,w])=>{
   const q=mk(S.mid,'slip tebal',`left:${x}px;top:${y}px;font-size:80px;color:${w}`,k);masuk(q,t-.06,{x:x<200?-900:900,r:x<200?-8:8,rot:r,d:.45})});
 const n=mk(S.mid,'a garis','left:110px;top:940px;width:860px;height:520px;box-shadow:0 26px 40px rgba(40,24,10,.3);padding:26px 60px');
 n.innerHTML='<div class="corm" style="font-size:66px;line-height:108px;color:#c2410c">mata kuliah pilihanmu</div>'+['Pengantar Manajemen','Bahasa Inggris','Hukum Pajak'].map(x=>`<div style="font:400 50px Kuas;line-height:111px;color:#17213f">□ &nbsp;${x}</div>`).join('')+'<div style="position:absolute;right:30px;bottom:14px;font:800 24px J;color:#8a93ab">CONTOH</div>';
 masuk(n,12.4,{y:900,r:6,rot:-1.2,d:.55});
 masuk(selotip(S.mid,435,915,0),12.8,{s:1.8,rot:-3});
 coret(S.mid,165,1096,90,90,'M8 48 L32 74 L86 6',13.8);coret(S.mid,165,1318,90,90,'M8 48 L32 74 L86 6',14.56);
 coret(S.mid,230,1290,620,140,'M40 70 C30 6 560 -8 590 60 C620 126 90 156 34 92',14.9,'#e8590c',9);
 serpih(S.fg,-190,330,300,340,'#0b57d0',-26);serpih(S.fg,940,1180,320,280,'#ffcf2e',24);serpih(S.fg,860,1780,380,240,'#e8590c',-8);
}

/* =============== 4. KOLASE: keunggulan =============== */
{const S=adegan(15.74,22.78,'meja',[[15.74,540,690,1.14,1],[16.5,515,740,1.11,-.6],[17.6,570,760,1.11,.8],[18.9,510,950,1.08,-.8],[20.5,540,940,1.02,0],[21.9,560,1040,1.09,.6],[22.78,540,900,1.04,0]]);
 serpih(S.bg,-100,200,480,520,'#2f74d8',-14);serpih(S.bg,720,1100,520,480,'#0a2255',12);
 const a=teks(S.mid,'corm','Di kelas, kamu bisa…',180,92,'#fffdf7');masuk(a,15.8,{x:-200,rot:-2});
 const f=cetak(S.mid,'aset/kelas.webp',70,340,900,700,'45% 50%');masuk(f,15.8,{y:-1300,r:12,rot:-1.6,d:.55});
 masuk(selotip(S.mid,440,312,0),16.2,{s:1.8,rot:2});
 const g=cetak(S.mid,'aset/grup.webp',590,1000,440,350,'50% 45%');masuk(g,18.9,{x:900,r:20,rot:4});
 [['bertemu tutor',16.5,60,960,-4],['tanya langsung',17.56,560,930,3.5],['diskusi bareng teman',18.94,110,1150,2.5],['lebih terarah',21.88,470,1300,-3]].forEach(([k,t,x,y,r])=>{
   const q=mk(S.mid,'catat',`left:${x}px;top:${y}px`,k);masuk(q,t-.05,{y:-500,r:-18,s:1.5,rot:r})});
 coret(S.mid,330,1390,160,90,'M10 10 C40 80 90 80 140 45 M108 38 L142 44 L130 76',22.1,'#ffd21f',10);
 serpih(S.fg,-180,1560,420,300,'#ffcf2e',-18);serpih(S.fg,940,120,280,320,'#fffdf7',20);
}

/* =============== 5. INFOGRAFIS =============== */
{const S=adegan(22.78,28.56,'kisi',[[22.78,540,720,1.12,0],[23.9,540,760,1.05,-.4],[25.0,540,860,1.02,0],[25.5,540,800,1.1,0],[26.4,540,900,1.02,0],[27.2,540,960,1.07,.4],[28.56,540,920,1.02,0]]);
 mk(S.mid,'tanda','','TTM ATPEM');
 [[760,22.78,25.3],[890,25.3,28.56]].forEach(([x,a,b])=>{const r=mk(S.mid,'ruas',`left:${x}px`,'<i></i>');ANIM.push(t=>r.firstChild.style.transform=`translateX(${-100+100*cl((t-a)/(b-a))}%)`)});
 const A=mk(S.mid,'a','left:0;top:0'),B=mk(S.mid,'a','left:0;top:0');
 ANIM.push(t=>{const p=io((t-25.12)/.26);A.style.transform=`translateY(${-1900*p}px) scaleY(${1+p*(1-p)})`;A.style.display=t<25.4?'block':'none';B.style.transform=`translateY(${1700*(1-p)}px) scaleY(${1+p*(1-p)})`;B.style.display=t>=25.12?'block':'none'});
 masuk(mk(A,'kuas','position:absolute;left:80px;top:240px;font-size:76px','tatap muka sebanyak'),22.85,{y:40});
 masuk(mk(A,'bebas','position:absolute;left:76px;top:345px;font-size:196px','8 PERTEMUAN'),23.05,{y:60});
 for(let i=0;i<8;i++){const tg=[2,4,6].includes(i),q=mk(A,'krt',`left:${80+(i%4)*235}px;top:${580+(i>>2)*265}px;width:215px;height:240px`,`<div class="bebas" style="color:inherit;font-size:160px;margin-top:22px">${i+1}</div><div style="font:800 24px J;height:30px"></div>`);
   masuk(q,23.1+i*.09,{y:90,s:.5});if(tg)ANIM.push(t=>{const on=t>24.14+(i-2)*.08;q.classList.toggle('ny',on);q.lastChild.textContent=on?'TUGAS':''})}
 masuk(mk(A,'pil','left:250px;top:1180px;width:580px;background:#fff;color:#12204d','Sabtu atau Minggu'),24.45,{y:80});
 masuk(mk(B,'kuas','position:absolute;left:80px;top:250px;font-size:84px','kontribusi nilai akhir'),25.2,{y:40});
 masuk(mk(B,'bebas','position:absolute;left:80px;top:370px;font-size:170px','HINGGA'),25.42,{y:60});
 const num=mk(B,'bebas','position:absolute;left:70px;top:540px;font-size:520px;color:#ffd21f;text-shadow:0 0 60px rgba(255,195,50,.55)','0%');masuk(num,25.7,{s:.6});
 mk(B,'a','left:80px;top:1060px;width:920px;height:64px;border-radius:14px;background:#3d4c9c');
 const bar=mk(B,'a','left:80px;top:1060px;height:64px;width:0;border-radius:14px;background:linear-gradient(90deg,#ffe88f,#ffbe28);box-shadow:0 0 40px rgba(255,195,50,.6)');
 [0,25,50,75,100].forEach(v=>mk(B,'bebas',`position:absolute;left:${80+v*9.2-(v==100?70:v?30:0)}px;top:1140px;font-size:52px`,v));
 ANIM.push(t=>{const v=Math.round(50*out((t-26.14)/1.0));num.textContent=v+'%';bar.style.width=v*9.2+'px'});
 masuk(mk(B,'pil','left:300px;top:1225px;width:480px;background:linear-gradient(170deg,#ffe88f,#ffbe28);color:#12204d;font-size:34px','sesuai ketentuan*'),27.8,{y:60});
 masuk(mk(B,'c','top:1345px;font:500 28px/1.55 J;color:#cdd5ff','*Hadir minimal 5 dari 8 pertemuan. Kontribusi 50% berlaku jika skor UAS<br>minimal 30 (skala 100) dan nilai tutorial di atas nilai UAS.'),26.5,{y:30});
 [[-120,520,240,'#3a479c',-18],[940,380,200,'#ffbe28',22],[900,1480,260,'#3a479c',14],[-90,1700,230,'#2fd6a0',-10]].forEach(([x,y,w,c,r])=>mk(S.fg,'a',`left:${x}px;top:${y}px;width:${w}px;height:${w}px;border-radius:34px;background:${c};rotate:${r}deg`));
}

/* =============== 6. KOLASE: kenapa =============== */
{const S=adegan(28.56,35.58,'kertas',[[28.56,540,780,1.12,-1],[29.8,540,880,1.03,0],[30.5,570,850,1.07,.7],[31.4,560,900,1.07,.3],[32.5,520,950,1.06,-.6],[33.5,540,930,1.02,0],[34.2,540,985,1.05,0],[35.58,540,960,1.03,.4]]);
 serpih(S.bg,520,330,620,900,'#1d5fc4',7);serpih(S.bg,-90,1050,520,520,'#ffcf2e',-14);
 const a=teks(S.mid,'corm','Jadi, kalau kamu ingin…',180,92);masuk(a,28.6,{x:-200,rot:-2});
 const m=mk(S.mid,'a','left:220px;top:320px','<img src="aset/m2_stiker.png" style="width:900px;filter:drop-shadow(0 24px 26px rgba(30,20,5,.4));-webkit-mask-image:linear-gradient(#000 84%,transparent)">');masuk(m,28.62,{x:800,r:9,d:.55});
 [['lebih paham',30.42,400,-3],['lebih disiplin',31.22,600,2.5],['lebih siap ujian',32.34,800,-2]].forEach(([k,t,y,r])=>{
   const q=mk(S.mid,'slip tebal',`left:50px;top:${y}px;font-size:54px;color:#1d1a2e;padding-left:110px`,k);masuk(q,t-.05,{x:-800,rot:r});
   coret(S.mid,72,y+14,80,80,'M8 40 L30 66 L76 6',t+.22,'#0b57d0',13)});
 const c=mk(S.mid,'c','top:1290px','<span class="tebal" style="display:inline-block;font-size:92px;color:#fffdf7;background:#0b57d0;padding:26px 40px 34px;box-shadow:0 20px 34px rgba(30,20,5,.35)">Coba TTM ATPEM!</span>');masuk(c,34.02,{s:2.6,rot:-2.5,d:.3});
 serpih(S.fg,-190,120,320,300,'#0b57d0',-30);serpih(S.fg,900,1560,400,300,'#e8590c',16);
}

/* =============== 7. HURUF: tenggat =============== */
{const S=adegan(35.58,39.38,'birub',[[35.58,540,780,1.1,1],[36.6,540,880,1.02,0],[36.9,540,900,1.1,-.6],[37.6,540,900,1.03,0],[38.4,540,960,1.06,.4],[39.38,540,940,1.12,0]]);
 mk(S.bg,'full jendela');
 mk(S.mid,'sub','left:80px;top:170px','registrasi');masuk(S.mid.lastChild,35.62,{x:-200});
 H(S.mid,'PALING',70,290,620,210,36.28,{hit:[37.0]});H(S.mid,'LAMBAT',70,540,940,210,36.46,{hit:[37.0]});
 H(S.mid,'27',150,790,780,520,36.86,{kuning:1,jatuh:1,hit:[37.3,37.92]});
 H(S.mid,'JANUARI 2027',70,1340,940,150,37.3,{hit:[37.92]});
 banting(S.mid,700,210,340,'#ffd21f',16,37.0,{x:700,y:-700,r:80});
 const q=mk(S.mid,'pil','left:110px;top:1540px;width:860px;background:linear-gradient(135deg,#fff09a,#ffd21f 45%,#ffa60f);color:#0b1c4a;box-shadow:0 20px 34px rgba(2,10,40,.4)','Min. 20 orang per kelas. Ajak temanmu!');masuk(q,38.1,{y:200});
 buku(S.fg,-280,880,460,'#2c6ee0',34);buku(S.fg,900,1680,420,'#ffd21f',-24);
}

/* =============== 7b. HURUF: daftar =============== */
{const S=adegan(39.38,DUR,'birub',[[39.38,540,820,1.12,-1],[40.3,540,880,1.02,0],[41.2,540,930,1.05,0],[42.4,540,940,1.06,.4],[44,540,915,1.01,0]]);
 mk(S.bg,'full jendela');
 const lg=mk(S.mid,'a','left:450px;top:110px','<img src="aset/logo.png" style="width:180px">');masuk(lg,39.4,{y:-90});
 H(S.mid,'DAFTAR',110,330,860,230,39.38,{hit:[40.1]});H(S.mid,'SEKARANG',70,590,940,250,39.72,{kuning:1,hit:[40.1]});
 const d=mk(S.mid,'a','left:190px;top:790px','<img src="aset/duo_stiker.png" style="width:700px;filter:drop-shadow(0 26px 30px rgba(2,10,40,.5));-webkit-mask-image:linear-gradient(#000 86%,transparent)">');masuk(d,39.45,{y:700,r:-6,d:.55});
 const l=mk(S.mid,'pil','left:70px;top:1390px;width:940px;background:#fff;color:#0b1c4a;font-size:44px;padding:34px 20px;box-shadow:0 24px 44px rgba(2,10,40,.45)','contoh.ac.id/daftar');masuk(l,40.45,{s:1.8,d:.35});
 ANIM.push(t=>{if(t>41.6)l.style.transform=`scale(${1+.025*Math.max(0,Math.sin((t-41.6)*5))})`});
 masuk(mk(S.mid,'c','top:1530px;font:800 36px J;color:#ffd21f','Paling lambat 27 Januari 2027'),40.8,{y:40});
 masuk(mk(S.mid,'c','top:1592px;font:700 32px J;color:#fff','Tautan ada di caption'),41.3,{y:40});
 buku(S.fg,-280,1700,460,'#ffd21f',-18);buku(S.fg,890,200,380,'#2c6ee0',30);
}

/* ---------- caption (hanya bagian kolase & infografis) ---------- */
const CAP=[[4.74,7.6,'Di sinilah <b>TTM ATPEM</b> membantu.'],[7.6,12.35,'TTM ATPEM adalah Tutorial Tatap Muka <b>Atas Permintaan Mahasiswa</b>,'],
[12.4,15.7,'layanan belajar tatap muka untuk mata kuliah <b>yang kamu pilih</b>.'],[15.74,18.45,'Kamu bisa bertemu tutor, <b>bertanya langsung</b>,'],
[18.5,22.75,'berdiskusi dengan teman, dan mendapat arahan belajar yang <b>lebih terarah</b>.'],
[22.78,25.1,'Delapan pertemuan dan tugas tutorial'],[25.12,28.5,'juga dapat berkontribusi <b>hingga 50%</b> nilai akhir, sesuai ketentuan.'],
[28.56,32.0,'Jadi, kalau kamu ingin lebih paham, lebih disiplin,'],[32.05,35.55,'dan lebih siap menghadapi ujian, <b>coba TTM ATPEM</b>.']];

/* ---------- transisi sobekan kertas ---------- */
const sv=document.getElementById('sobek');
{const tepi=(x0,arah)=>{let p='';for(let y=0;y<=2320;y+=29){const v=Math.abs(Math.sin(y*12.9898+x0)*43758.5)%1;p+=`L${x0+arah*v*36} ${y} `}return p};
 const L=tepi(60,1);let R='';for(let y=2320;y>=0;y-=29){const v=Math.abs(Math.sin(y*7.31)*24634.6)%1;R+=`L${1440+v*36} ${y} `}
 sv.innerHTML=`<defs><pattern id="pk" width="900" height="900" patternUnits="userSpaceOnUse"><rect width="900" height="900" fill="#f6f1e4"/><image href="aset/kertas.png" width="900" height="900" opacity=".5"/></pattern></defs><path d="M60 0 ${L} ${R} Z" fill="url(#pk)"/><path d="M96 0 L96 2320" stroke="#0b57d0" stroke-width="26"/><path d="M130 0 L130 2320" stroke="#ffcf2e" stroke-width="14"/>`;}
const SOBEK=[7.6,15.74,22.78,28.56];

const BLUR={bg:5,mid:0,fg:13};
window.render=t=>{
  ANIM.forEach(f=>f(t));
  SEC.forEach((S,i)=>{
    const on=t>=S.a&&t<S.b;S.s.style.display=on?'block':'none';if(!on)return;
    const k=S.cam;let j=1;while(j<k.length-1&&t>k[j][0])j++;const a=k[j-1],b=k[j],p=io((t-a[0])/(b[0]-a[0]));
    let [,tx,ty,z,roll]=a.map((v,n)=>v+(b[n]-v)*p);
    tx+=5*Math.sin(t*1.7)+3*Math.sin(t*3.1);ty+=4*Math.sin(t*1.3+1);
    // guncangan saat hantaman
    for(const h of [1.72,3.5,3.95,37.0]){const e=t-h;if(e>0&&e<.4){ty+=22*Math.exp(-e*10)*Math.sin(e*55);roll+=.7*Math.exp(-e*10)*Math.sin(e*40)}}
    // huruf: diperas seperti kain saat pindah
    let wring=0,open=0;
    if(S.a===0||S.a===35.58)wring=Math.pow(cl((t-(S.b-.22))/.22),2);
    if(S.a===4.74||S.a===39.38)open=Math.pow(1-cl((t-S.a)/.3),2);
    for(const n in P){const [d,pf]=P[n],el=S[n],zp=Math.max(1,1+(z-1)*pf),cx=540+(tx-540)*pf,cy=900+(ty-900)*pf;
      el.style.transform=`translate(540px,900px) rotate(${roll*(.6+.4*pf)+34*wring-24*open}deg) scale(${zp*(1-.6*wring+.7*open)}) skewX(${26*wring-14*open}deg) translate(${-cx}px,${-cy}px)`;
      const blur=BLUR[n]+14*wring+12*open;el.style.filter=blur>.4?`blur(${blur.toFixed(1)}px)`:'none'}
  });
  // sobekan
  let m=null;for(const s of SOBEK)if(t>s-.3&&t<s+.34)m=(t-(s-.3))/.64;
  sv.style.display=m===null?'none':'block';
  if(m!==null)sv.style.transform=`translateX(${1150-2750*io(m)}px) rotate(-2.5deg)`;
  const c=CAP.find(c=>t>=c[0]&&t<c[1]),box=document.getElementById('cap'),el=box.firstElementChild;
  el.style.display=c?'inline-block':'none';
  if(c){box.className=(t>=22.78&&t<28.56)?'info':'kol';if(el._i!==c){el.innerHTML=c[2];el._i=c}el.style.opacity=out((t-c[0])/.18)}
};
window.ready=Promise.all(['500 40px J','700 40px J','800 40px J','40px Anton','860 40px Archivo','40px Bebas','italic 600 40px Corm','40px Kuas'].map(f=>document.fonts.load(f)))
 .then(()=>document.fonts.ready).then(()=>Promise.all([...document.images].map(i=>i.decode()))).then(()=>{
  // regang huruf pas ke kotaknya (diukur saat semua terlihat)
  document.querySelectorAll('.H').forEach(q=>{const w=q.offsetWidth;if(w)q.style.transform=`scaleX(${q._w/w})`});
  window.render(0)});

