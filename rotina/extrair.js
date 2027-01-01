// Abre o painel público Correição em Dados (CGU), filtra a UFS e salva as respostas dos visuais.
const {chromium}=require(process.argv[2]+'/node_modules/playwright-core'),fs=require('fs');
const OUT=process.argv[3],UFS='Fundação Universidade Federal de Sergipe';
const PG={visao:'ReportSectioneda2bb0599f46b417d72',sanc:'ReportSection2ac515113dcd02153f04',tac:'ReportSection2e6a13b2a00be433135f',comp:'ReportSection98689a640fd8c9ea1d9c',proc:'ReportSectionc1a4b9936258bf52c254',anal:'ReportSectioneb032019ce797e604551',atac:'ReportSectiondf10feaa1c9885e4300b'};
const f=(t,c,v)=>({$schema:'http://powerbi.com/product/schema#basic',target:{table:t,column:c},operator:'In',values:[v],filterType:1}),C=f('Corregedoria','Descrição Corregedoria Topo',UFS);
(async()=>{
const b=await chromium.launch({executablePath:process.env.CHROME||'/usr/bin/google-chrome',proxy:process.env.HTTPS_PROXY?{server:process.env.HTTPS_PROXY}:undefined});
const p=await b.newPage({viewport:{width:1400,height:900}});let etapa='inicio',pend=0,ult=Date.now(),buf={},falhas=new Set;
const eQ=u=>/querydata|\/query/i.test(u);
p.on('request',r=>{if(eQ(r.url())){pend++;ult=Date.now()}});
p.on('requestfailed',r=>{falhas.add(new URL(r.url()).host);if(eQ(r.url())){pend--;ult=Date.now()}});
p.on('response',async r=>{if(!eQ(r.url()))return;const e=etapa;try{(buf[e]??=[]).push({req:r.request().postData(),res:await r.text()})}catch{}pend--;ult=Date.now()});
const calma=async(min=4000)=>{const t=Date.now();while(Date.now()-t<30000){await p.waitForTimeout(300);if(Date.now()-t>min&&pend<=0&&Date.now()-ult>1800)return}};
const api=(m,a)=>p.evaluate(([m,a])=>powerbi.get(document.querySelector('#painelPowerBi'))[m](a),[m,a]);
await p.goto('https://centralpaineis.cgu.gov.br/visualizar/corregedorias',{timeout:60000});await calma(9000);
const passo=async(nome,pg,fil)=>{etapa='transicao';if(fil)await api('setFilters',fil);etapa=nome;await api('setPage',PG[pg]);await calma()};
try{
await passo('br','comp',[]);
await passo('visao','visao',[C]);await passo('comp','comp');await passo('sanc','sanc');await passo('tac','tac');await passo('proc','proc');await passo('atac','atac');
await passo('anal','anal');
for(const [i,t] of ['Acusatórios','Investigativos'].entries())for(const s of ['CGU-PAD','ePAD','CGU-PJ']){etapa=`lista_${i}_${s}`;await api('setFilters',[C,f('Tipo Processo','Descrição Tipo Processo',t),f('Procedimento','FontePadrao',s)]);await calma(3000)}
etapa='lista_priv';await api('setFilters',[C,f('Tipo Pessoa','Descrição Tipo Pessoa','Ente Privado')]);await calma(3000);
// município do fato, usado para definir o campus
const M=m=>f('Municipio Local Fato','Descrição Município',m);
for(const m of ['ARACAJU','ITABAIANA','LAGARTO','LARANJEIRAS','NOSSA SENHORA DA GLORIA']){etapa='mun_'+m;await api('setFilters',[C,M(m)]);await calma(2500)}
for(const t of ['Acusatórios','Investigativos']){etapa='mun_SAO CRISTOVAO_'+t;await api('setFilters',[C,M('SAO CRISTOVAO'),f('Tipo Processo','Descrição Tipo Processo',t)]);await calma(2500)}
}finally{fs.writeFileSync(OUT,JSON.stringify(buf));console.log('etapas:',Object.entries(buf).map(([k,v])=>k+'='+v.length).join(' '));if(falhas.size)console.log('hosts com falha:',[...falhas].join(', '));await b.close()}
})().catch(e=>{console.error('FALHA NA EXTRAÇÃO:',e.message);process.exit(1)});
