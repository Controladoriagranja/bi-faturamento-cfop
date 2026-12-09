"""Servidor exclusivo em loopback. SELECT no banco, Excel em cópias locais."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from datetime import date,timedelta
import csv,getpass,hashlib,json,os,re,secrets,socket,subprocess,threading,time,webbrowser
from urllib.parse import urlparse
from alimentacao_fob.configuracao import load_config,connect,safe_error
from geracao_local.regras import DEFAULT,validar,tratar

ROOT=Path(__file__).resolve().parents[2]
STATE=ROOT/'outputs'/'geracao-local'
AUTOMACAO=Path.home()/'Documents'/'cfop 2026'/'Automacao'
MODEL=AUTOMACAO.parent/'AnalisePreco01a31_out.xlsx'
SCRIPT=Path(__file__).with_name('Gerar-Planilha.ps1')
PORT=8766
TOKEN=secrets.token_urlsafe(32)
JOBS={};LOCK=threading.Lock();PREVIEWS={}

def periodo(payload):
    a=date.fromisoformat(payload['inicio']);b=date.fromisoformat(payload['fim'])
    if a>b or a.year!=2026 or (a.year,a.month)!=(b.year,b.month):
        raise ValueError('Selecione um intervalo dentro de um único mês de 2026.')
    return a,b

def consultar(a,b):
    load_config()
    with connect() as conn:
        rows=conn.execute('SELECT * FROM comercial.faturamento_cfop WHERE data >= %s AND data < %s ORDER BY unidade_documento,data,serie,nota_numero,produto,id',(a,b+timedelta(days=1))).fetchall()
        if len(rows)>70000:raise ValueError('Acima de 70 mil itens. Reduza o intervalo.')
        # Chave comprovada da view. Não adiciona empresa/unidade/data à associação.
        donors=conn.execute("""WITH chaves AS (
          SELECT DISTINCT NULLIF(ltrim(btrim(cliente),'0'),'' ) cliente,
            NULLIF(ltrim(btrim(produto),'0'),'') produto,NULLIF(ltrim(btrim(pedido),'0'),'') pedido,valor_total_faturado valor
          FROM comercial.faturamento_cfop WHERE data >= %s AND data < %s
            AND btrim(cfop) ~ '^[56](923|924)(-|$)')
        SELECT f.* FROM comercial.faturamento_cfop f JOIN chaves c
          ON NULLIF(ltrim(btrim(f.cliente),'0'),'')=c.cliente
          AND NULLIF(ltrim(btrim(f.produto),'0'),'')=c.produto
          AND NULLIF(ltrim(btrim(f.pedido),'0'),'')=c.pedido AND f.valor_total_faturado=c.valor
        WHERE f.data >= '2026-01-01' AND btrim(f.cfop) ~ '^[56](118|119|122)(-|$)'
        ORDER BY f.id""",(a,b+timedelta(days=1))).fetchall()
    return rows,donors

def save_json(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,default=str,indent=2),encoding='utf-8')

def write_csv(path,rows):
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,delimiter=';');w.writeheader();w.writerows(rows)

def restaurar_job(job):
    if not re.fullmatch(r'[a-f0-9]{32}',job):return None
    folder=(STATE/job).resolve()
    receipts=sorted((folder/'excel').glob('conferencia_*.json'))
    if not receipts:return None
    try:
        receipt=json.loads(receipts[-1].read_text(encoding='utf-8-sig'))
        output=Path(receipt['arquivo']).resolve()
        if not output.is_relative_to(folder) or not output.exists():return None
        info=dict(status='concluido',mensagem='Planilha disponível. Preencha as células amarelas no Excel.',arquivo=str(output),recibo=receipt)
        JOBS[job]=info
        return info
    except (OSError,ValueError,KeyError):return None

def worker(job,preview):
    info=JOBS[job];folder=STATE/job
    try:
        folder.mkdir(parents=True)
        write_csv(folder/'entrada.csv',preview['rows'])
        write_csv(folder/'exclusoes.csv',preview['excluded'])
        write_csv(folder/'vinculos.csv',preview['links'])
        save_json(folder/'regras.json',preview['rules'])
        save_json(folder/'auditoria.json',dict(usuario_windows=getpass.getuser(),inicio=preview['inicio'],fim=preview['fim'],origem='comercial.faturamento_cfop (SELECT)',resumo=preview['summary'],regras_sha256=preview['digest'],chave_vinculo='cliente/produto/pedido sem zeros + valor_total_faturado exato',snapshot='Prévia confirmada pelo usuário; sem nova consulta ao gerar'))
        cmd=[str(Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'),'-NoProfile','-ExecutionPolicy','Bypass','-File',str(SCRIPT),'-Base',str(folder/'entrada.csv'),'-Modelo',str(MODEL),'-Competencia',preview['inicio'][:7],'-ModoPreenchimento','-DataInicio',preview['inicio'],'-DataFim',preview['fim'],'-SaidaDir',str(folder/'excel')]
        info['status']='gerando';info['mensagem']='Gerando a cópia no Excel. Pode levar alguns minutos.'
        with (folder/'execucao.log').open('w',encoding='utf-8') as log:
            proc=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=1800,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if proc.returncode:raise ValueError('O Excel não concluiu. Abra o log desta execução para conferir a linha da falha.')
        receipts=sorted((folder/'excel').glob('conferencia_*.json'))
        if not receipts:raise ValueError('Recibo de geração não encontrado.')
        receipt=json.loads(receipts[-1].read_text(encoding='utf-8-sig'));output=Path(receipt['arquivo']).resolve()
        if not output.is_relative_to(folder.resolve()) or not output.exists():raise ValueError('Saída fora da pasta da execução.')
        info.update(status='concluido',mensagem='Excel gerado. Preencha as células amarelas e confira as pendências.',arquivo=str(output),recibo=receipt)
    except subprocess.TimeoutExpired:info.update(status='erro',mensagem='Tempo limite do Excel atingido; nenhuma saída foi homologada.')
    except Exception as e:info.update(status='erro',mensagem=str(e) if isinstance(e,ValueError) else safe_error(e))

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,status,data,kind='application/json; charset=utf-8'):
        body=json.dumps(data,ensure_ascii=False,default=str).encode() if kind.startswith('application/json') else data
        self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; frame-ancestors 'none'")
        self.end_headers();self.wfile.write(body)
    def allowed(self):return self.headers.get('Host')==f'127.0.0.1:{PORT}'
    def do_GET(self):
        if not self.allowed():return self.send(403,{'erro':'Acesso somente pelo endereço local.'})
        path=urlparse(self.path).path
        if path=='/api/bootstrap':
            recentes=[]
            for folder in sorted(STATE.glob('*'),key=lambda p:p.stat().st_mtime,reverse=True):
                info=restaurar_job(folder.name)
                if info:recentes.append(dict(job=folder.name,competencia=info['recibo'].get('competencia')))
                if len(recentes)>=3:break
            return self.send(200,dict(token=TOKEN,usuario=getpass.getuser(),rules=DEFAULT,modelo_disponivel=MODEL.exists(),recentes=recentes,origem='PostgreSQL — faturamento_cfop; conexão local existente. Não extrai novos relatórios do Agrosys.'))
        if path.startswith('/api/jobs/'):
            parts=path.split('/');job=parts[3];info=JOBS.get(job) or restaurar_job(job)
            if not info:return self.send(404,{'erro':'Execução não encontrada.'})
            if len(parts)==4:return self.send(200,{k:v for k,v in info.items() if k!='arquivo'})
            if parts[-1]=='download' and info['status']=='concluido':
                p=Path(info['arquivo']);body=p.read_bytes()
                self.send_response(200);self.send_header('Content-Type','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');self.send_header('Content-Disposition',f'attachment; filename="{p.name}"');self.send_header('Content-Length',str(len(body)));self.end_headers();return self.wfile.write(body)
            if parts[-1]=='log':
                p=STATE/job/'execucao.log';body=p.read_bytes() if p.exists() else b'Aguardando inicio.'
                return self.send(200,body,'text/plain; charset=utf-8')
        static={'/':'gerar-planilha.html','/gerar-planilha.html':'gerar-planilha.html','/assets/js/geracao-local.js':'assets/js/geracao-local.js','/assets/css/geracao-local.css':'assets/css/geracao-local.css','/assets/css/app.css':'assets/css/app.css','/assets/img/logo-granja-brasilia-clara.png':'assets/img/logo-granja-brasilia-clara.png'}
        font='/assets/vendor/geist/files/geist-latin-wght-normal.woff2'
        static[font]=font.lstrip('/')
        if path not in static:return self.send(404,{'erro':'Recurso não encontrado.'})
        p=ROOT/static[path];ext=p.suffix
        return self.send(200,p.read_bytes(),{'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.png':'image/png','.woff2':'font/woff2'}[ext])
    def do_POST(self):
        if not self.allowed() or self.headers.get('Origin')!=f'http://127.0.0.1:{PORT}' or not secrets.compare_digest(self.headers.get('X-Local-Token',''),TOKEN):
            return self.send(403,{'erro':'Reabra a página pelo BAT local.'})
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<100000:raise ValueError('Pedido inválido.')
            payload=json.loads(self.rfile.read(size));path=urlparse(self.path).path
            if path=='/api/preview':
                a,b=periodo(payload);rules=validar(payload['rules']);raw,donors=consultar(a,b)
                if not raw:raise ValueError('Não há faturamento nesse intervalo no banco.')
                rows,excluded,links,summary=tratar(raw,donors,rules)
                if not rows:raise ValueError('Todas as linhas foram excluídas. Revise as regras.')
                key=secrets.token_hex(16);digest=hashlib.sha256(json.dumps(rules,sort_keys=True).encode()).hexdigest()
                PREVIEWS.clear();PREVIEWS[key]=dict(rows=rows,excluded=excluded,links=links,summary=summary,rules=rules,digest=digest,inicio=str(a),fim=str(b),time=time.time())
                return self.send(200,dict(preview=key,summary=summary,regras_sha256=digest,amostra_exclusoes=[{k:r.get(k) for k in ['unidade_documento','nota_numero','produto','cfop','regra_exclusao']} for r in excluded[:30]],amostra_vinculos=links[:30]))
            if path=='/api/generate':
                preview=PREVIEWS.get(payload.get('preview'))
                if not preview or time.time()-preview['time']>1800:raise ValueError('Consulte a prévia novamente; ela expirou.')
                if not MODEL.exists():raise ValueError('Modelo original de outubro não encontrado na pasta cfop 2026.')
                with LOCK:
                    if any(j['status'] in ('preparando','gerando') for j in JOBS.values()):raise ValueError('Já existe uma geração em andamento. Aguarde.')
                    job=secrets.token_hex(16);JOBS[job]=dict(status='preparando',mensagem='Preparando arquivos de entrada.')
                threading.Thread(target=worker,args=(job,preview),daemon=True).start()
                return self.send(202,dict(job=job))
            return self.send(404,{'erro':'Operação inexistente.'})
        except Exception as e:return self.send(400,{'erro':str(e) if isinstance(e,(ValueError,KeyError)) else safe_error(e)})

class LocalServer(ThreadingHTTPServer):
    allow_reuse_address=False
    def server_bind(self):
        if os.name=='nt':self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        super().server_bind()

def main():
    STATE.mkdir(parents=True,exist_ok=True)
    server=LocalServer(('127.0.0.1',PORT),Handler)
    if '--sem-abrir' not in __import__('sys').argv:webbrowser.open(f'http://127.0.0.1:{PORT}')
    print(f'Gerador local: http://127.0.0.1:{PORT}',flush=True)
    server.serve_forever()

if __name__=='__main__':main()
