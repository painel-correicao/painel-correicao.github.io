# Lê o que extrair.js salvou, confere com os totais do painel da CGU e monta o HTML. Uso: montar.py bruto.json modelo.html saida.html
import sys,json,datetime as DT
bruto,modelo,saida=sys.argv[1:4]; B=json.load(open(bruto))
def decode(q):
    out=[]
    for r in json.loads(q['res']).get('results',[]):
        data=r['result']['data']
        if 'dsr' not in data: continue
        sel={s['Value']:s['Name'] for s in data['descriptor']['Select'] if s}
        for ds in data['dsr']['DS']:
            vd=ds.get('ValueDicts',{}); rows=[]
            def walk(phs,ctx):
                for ph in phs:
                    for rr in ph.values():
                        sch=None;prev=[]
                        for row in rr:
                            sch=row.get('S',sch)
                            if sch is None: continue
                            if 'C' in row or 'R' in row or 'Ø' in row:
                                c=iter(row.get('C',[]));R=row.get('R',0);N=row.get('Ø',0)
                                vals=[None if N>>i&1 else prev[i] if R>>i&1 else next(c,None) for i in range(len(sch))]
                            else: vals=[row.get(s['N']) for s in sch]
                            prev=vals;rec=dict(ctx)
                            for s,v in zip(sch,vals):
                                if 'DN' in s and isinstance(v,int): v=vd[s['DN']][v]
                                rec[sel.get(s['N'],s['N'])]=v
                            rows.append(rec); walk(row.get('M',[]),rec)
            walk(ds.get('PH',[]),{}); out.append((rows,ds.get('IC',False)))
    return out
T={e:[d for q in v for d in decode(q)] for e,v in B.items()}
def tab(e,campo):
    for rows,ic in reversed(T.get(e,[])):
        if any(campo in r for r in rows):
            if not ic: sys.exit(f'PAROU: lista incompleta em {e} ({campo}), {len(rows)} linhas')
            return [r for r in rows if campo in r]
    return []
def val(e,trecho):
    for rows,_ in reversed(T.get(e,[])):
        for r in rows:
            for k,v in r.items():
                if trecho in k: return float(v) if v is not None else 0
    sys.exit(f'PAROU: o painel não devolveu "{trecho}" em {e}')
d=lambda v: None if v in (None,'') else round(v/864e5)
def nup(n):
    n=(n or '').strip()
    return f'{n[:5]}.{n[5:11]}/{n[11:-2]}-{n[-2:]}' if n.isdigit() and len(n) in(15,17) else n
MP='Monitoramento Procedimento.';MS='Monitoramento Sanção.';ID='Procedimento.ID Procedimento';SID='Sum(Sanção.ID Sanção)'
L=[r for e in B if e.startswith('lista_') and e!='lista_priv' for r in tab(e,ID)]
priv={r[ID] for r in tab('lista_priv',ID)}
K=sorted([r['DimAssunto.Descrição Assunto'] for r in tab('proc','DimAssunto.Descrição Assunto')],key=len,reverse=True)
CAMPUS={'SAO CRISTOVAO':'São Cristóvão','ARACAJU':'Aracaju','ITABAIANA':'Itabaiana','LAGARTO':'Lagarto','LARANJEIRAS':'Laranjeiras','NOSSA SENHORA DA GLORIA':'Nossa Senhora da Glória'}
MUN={}
for e in B:
    if e.startswith('mun_'):
        for r in tab(e,ID): MUN.setdefault(r[ID],set()).add(CAMPUS[e.split('_')[1]])
P,S={},{}
def sanc(r,n):
    i=r.get(SID)
    if i is None or i in S: return
    g=lambda k:next((v for a,v in r.items() if a.endswith(k) and v not in(None,'')),None)
    pj=r.get('DimTipoPessoaSancao.DescTipoPessoa')=='Pessoa Jurídica'; ju=g('Justificativa Situação Sanção') or ''
    doc=g('CNPJCPF Punido Anonimizado') or g('Punido.CNPJCPF Anonimizado') or ''; nome=g('Nome do Agente Anonimizado') or g('Social Punido Anonimizado') or ''
    emp=pj and '*' not in doc  # só empresas são identificadas; pessoa física nunca
    S[i]=dict(n=n,p='Ente privado' if pj else 'Agente público',q=nome if emp else ('Pessoa física' if pj else 'Agente público'),d=doc if emp else '',
      c=g('Descrição Categoria Sanção') or 'Não informada',na=g('Descrição Natureza Sanção') or '',ab=g('DescAbrangenciaDefinidaDecisaoJudicial') or '',s=r.get('Sanção.Descrição da Situação Sanção') or '',ju=ju,
      fu=(r.get('Fundamento Sanção Concatenado.DescFundamentoSancao') or 'Não informado').split(' (')[0],en=r.get('Enquadramento Sanção Concatenado.Descrição Grupo Enquadramento') or '',v=r.get('Sum('+MS+'Valor Multa)'),
      pu=d(r.get(MS+'Data Publicação Sanção')),i=d(r.get(MS+'Data Inicial Sanção')),f=d(r.get(MS+'Data Final Sanção')),ca=r.get('Sanção.Cadastro') or '',uf=r.get('Sanção.UF') or '',
      x=0 if ju.startswith(('Anulada','Suspensa')) else 1)  # a CGU não conta anuladas e suspensas
for r in L:
    sanc(r,nup(r[MP+'Numero do processo'])); i=r[ID]
    if i in P: continue
    t=r['Grupo Assunto.Descrição Grupo Assunto'] or '';A=[]
    for k in K:
        if k in t: t=t.replace(k,'');A.append(K.index(k))
    loc=r['Local Fato Concatenado.Descrição Grupo Local Fato'] or ''
    P[i]=dict(n=nup(r[MP+'Numero do processo']),c=r['Tipo Processo.Descrição Tipo Processo'][0],t=r['Tipo Processo.Descrição Tipo Processo Completo'],s=r['Situação Processo.Descrição Situação'],f=r['Procedimento.FontePadrao'],p='E' if i in priv else 'A',a=A,l=sorted(MUN.get(i,())) or ['Outras cidades' if loc else 'Não informada'],
      ci=d(r[MP+'Data da Ciencia Irregularidade']),i=d(r[MP+'Data de Instauracao']),r=d(r[MP+'Data do Relatorio']),j=d(r[MP+'Data do Julgamento']),o=d(r[MP+'Data da Conclusão']),dj=r['Sum(Monitoramento Procedimento.Dias entre Instauracao e Julgamento)'])
for r in tab('anal','Punido.CNPJCPF Anonimizado'): sanc(r,'')
def assuntos(t):
    t=t or '';A=[]
    for k in K:
        if k in t: t=t.replace(k,'');A.append(k)
    return A
TC=[dict(n=nup(x[MP+'Numero do processo']),s=x['Situação TAC.Descrição Situação TAC'],c=x['Sanção Cabível TAC.Descrição Tipo Penalidade'],a=assuntos(x['Grupo Assunto.Descrição Grupo Assunto']),e=x.get('Enquadramento TAC Concatenado.Descrição Grupo Fundamentação Legal') or '',dg=x['Sum(Monitoramento TAC.Dias entre Incicio da Negociacao e Publicacao)'],dk=x['Sum(Monitoramento TAC.Dias entre Inicio-Final Cumprimento)'],p=d(x['Data Publicação TAC.Data']),i=d(x['Monitoramento TAC.Data Inicio Prazo Cumprimento']),f=d(x['Monitoramento TAC.Data Fim Prazo Cumprimento'])) for x in tab('atac','Monitoramento TAC.ID TAC')]
ab=[p for p in P.values() if p['o'] is None]; ok=[s for s in S.values() if s['x']]
med=val('comp','Tempo Médio Procedimentos em Andamento (Card)'); hoje=round(med+sum(p['i'] for p in ab)/len(ab))
carga=d(val('visao','Data Carga Painel'))
erros=[]
def conf(n,a,b,tol=0.006):
    print(f'{"ok " if abs(a-b)<=tol else "ERRO"} {n}: painel novo {a:g}, CGU {b:g}')
    if abs(a-b)>tol: erros.append(n)
conf('processos instaurados',len(P),val('proc','(expr.'+MP+'Qtd Procedimentos)'));conf('em andamento',len(ab),val('comp','Qtd Procedimentos em Andamento (Card)'));conf('concluídos',len(P)-len(ab),val('comp','Qtd Procedimentos Concluidos (Card)'))
for c in CAMPUS.values(): print('cidade',c,sum(c in p['l'] for p in P.values()))
if len(MUN)<0.8*len(P): erros.append('município do fato')
conf('processos de entes privados',sum(p['p']=='E' for p in P.values()),val('visao','Qtd Procedimentos (Ente Privado)'))
conf('em andamento há mais de 2 anos (%)',sum(hoje-p['i']>730 for p in ab)/len(ab),val('comp','Qtd Procedimentos em Andamento + 2 Anos (% - Card)'))
conf('sanções',len(ok),val('comp',MS+'Qtd Sanções'));conf('sanções vigentes',sum(s['s']=='Ativa' for s in ok),val('comp','Qtd Sanções Ativas'))
conf('sanções a agentes públicos',sum(s['p'][0]=='A' for s in ok),val('sanc','Qtd Sanções  (Agente Público)'));conf('sanções a entes privados',sum(s['p'][0]=='E' for s in ok),val('sanc','Qtd Sanções (Entes Privados)'))
conf('multas (R$)',sum(s['v'] or 0 for s in ok),val('sanc','Total Multas Aplicadas'));conf('TAC',len(TC),val('visao','Qtd TAC'))
md=lambda c:(lambda v:sum(v)/len(v) if v else 0)([t[c] for t in TC if t[c] is not None])
conf('dias até celebrar o TAC',md('dg'),val('tac','celebração do TAC'));conf('dias de cumprimento do TAC',md('dk'),val('tac','cumprimento TAC'))
AS={};
for s in ok:
    a=DT.date.fromordinal(719163+s['i']).year if s['i'] is not None else None; AS[a]=AS.get(a,0)+1
for r in tab('sanc','Data Inicio Sanção.Ano'):
    if AS.get(r['Data Inicio Sanção.Ano'],0)!=r[MS+'Qtd Sanções']: erros.append(f"sanções de {r['Data Inicio Sanção.Ano']}")
for r in tab('sanc','Fundamento Sanção.Descrição Grupo Fundamento'):
    n=r['Fundamento Sanção.Descrição Grupo Fundamento'].split(' (')[0]
    if sum(s['fu']==n for s in ok)!=r[MS+'Qtd Sanções']: print('aviso: fundamento',n,sum(s['fu']==n for s in ok),'x',r[MS+'Qtd Sanções'])
if erros: sys.exit('PAROU, não conferiu com o painel da CGU: '+', '.join(erros))
# O arquivo leva só o que os gráficos usam: sem número de processo, nome, CNPJ nem datas completas.
yr=lambda x: None if x is None else DT.date.fromordinal(719163+x).year
PP=[dict(c=p['c'],t=p['t'],s=p['s'],f=p['f'],p=p['p'],a=p['a'],l=p['l'],y=yr(p['i']),z=yr(p['o']),dias=hoje-p['i'] if p['o'] is None else p['dj']) for p in P.values()]
SS=[dict(p=s['p'],c=s['c'],na=s['na'],s=s['s'],fu=s['fu'],ca=s['ca'],v=s['v'],y=yr(s['i'])) for s in ok]
TT=[dict(s=x['s'],c=x['c'],a=x['a'],dg=x['dg'],dk=x['dk'],y=yr(x['p'])) for x in TC]
for z in (PP,SS,TT): z.sort(key=lambda r:json.dumps(r,sort_keys=True,ensure_ascii=False))
D=dict(hoje=hoje,carga=carga,K=K,P=PP,T=TT,S=SS,
 of=dict(inel=val('sanc','Ex-Servidores Inelegíveis'),rein=val('sanc','Qtd Sanções Reintegradas'),reinp=val('sanc','Reintegradas (%)'),cor=val('visao','por Corrupção (%)'),tc=val('tac','celebração do TAC'),tk=val('tac','cumprimento TAC'),uf=[[r['Sanção.UF'] or 'Não informada',r[MS+'Qtd Sanções']] for r in tab('sanc','Sanção.UF')]))
open(saida,'w').write(open(modelo).read().replace('/*DADOS*/null',json.dumps(D,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')))
dd=lambda x:DT.date.fromordinal(719163+x).strftime('%d/%m/%Y')
json.dump(dict(carga=dd(carga),instaurados=len(P),andamento=len(ab),mais2anos=sum(hoje-p['i']>730 for p in ab),sancoes=len(ok),vigentes=sum(s['s']=='Ativa' for s in ok),tac=len(TC)),open(saida.replace('.html','_resumo.json'),'w'),ensure_ascii=False)
print('carga da CGU:',dd(carga),'| consulta:',dd(hoje))
