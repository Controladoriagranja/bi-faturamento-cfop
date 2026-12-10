"""Pacote completo sobre a ultima entrega, sem Docker, deploy ou escrita no banco."""
import ast,hashlib,json,zipfile
from pathlib import Path,PurePosixPath


def main():
    root=Path(__file__).resolve().parents[2]
    out=root/'artifacts/fretes-operacionais-20261209';out.mkdir(parents=True,exist_ok=True)
    source=root/'artifacts/parametros-cfop-dezembro-20261209/api_zootecnico_completo_parametros_atuais.zip'
    files={}
    with zipfile.ZipFile(source) as z:
        for info in z.infolist():
            if info.is_dir():continue
            p=PurePosixPath(info.filename)
            assert not p.is_absolute() and '..' not in p.parts and p.parts[0]=='api_zootecnico'
            files[info.filename]=z.read(info)
    overlays={'parametros_cfop/fretes.py':'backend/parametros_cfop/fretes.py',
              'bi_generic/comparativo_fob/master_data.py':'backend/fob/master_data.py',
              'bi_generic/comparativo_fob/manual_freight.py':'backend/fob/manual_freight.py',
              'bi_generic/comparativo_fob/feeding.py':'backend/modules/frete_integracao/feeding.py',
              'bi_generic/comparativo_fob/costs_views.py':'backend/modules/frete_integracao/costs_views.py',
              'parametros_cfop/sql/002_vinculacao_ampliada.sql':'backend/sql/008_faturamento_vinculacao_ampliada.sql'}
    changes=[]
    for target,local in overlays.items():
        name='api_zootecnico/'+target;data=(root/local).read_bytes()
        if target.endswith('.py'):ast.parse(data.decode('utf-8-sig'))
        before=files.get(name)
        changes.append(dict(caminho=target,acao='substituir' if before else 'adicionar',
                            sha256_antes=hashlib.sha256(before).hexdigest() if before else None,
                            sha256_depois=hashlib.sha256(data).hexdigest()))
        files[name]=data
    main_name='api_zootecnico/servico_zootecnico.py'
    before=files[main_name]
    assert b'criar_router_fretes_operacionais' not in before
    files[main_name]=before+b'\r\nfrom parametros_cfop.fretes import criar_router_fretes_operacionais\r\napp.include_router(criar_router_fretes_operacionais(banco))\r\n'
    ast.parse(files[main_name].decode('utf-8-sig'))
    changes.append(dict(caminho='servico_zootecnico.py',acao='substituir',alteracao='Somente acrescenta registro do router de fretes.',sha256_antes=hashlib.sha256(before).hexdigest(),sha256_depois=hashlib.sha256(files[main_name]).hexdigest()))
    view_applied=(out/'view-aplicada.json').exists()
    manifest=dict(base=str(source.relative_to(root)),base_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        arquivos=changes,permissao='comercial.frete.editar',rota='/api/comercial/fretes-operacionais',
        configuracao=['FOB_MASTER_ENABLED=1','FRETE_WRITE_DATABASE_URL: DSN privado do escritor de fretes existente'],
        acessos_escritor=['SELECT faturamento_cfop, views de faturamento e frete manual',
                        'INSERT/UPDATE frete_manual_nf','INSERT cfop_param_evento e USAGE da respectiva sequencia'],
        regra='Tipo 1 com origem zero/nula: frete total manual / peso integral NF; original valido preservado; Januaria usa custo mensal no tipo 1 e zero em tipos maiores que 1.',
        sql_preparado='parametros_cfop/sql/002_vinculacao_ampliada.sql',sql_aplicado=view_applied,
        banco_financeiro_alterado=False,docker_executado=False,deploy_executado=False,
        observacoes=['As tabelas existentes sao reaproveitadas; nao executar novamente 001_criar_parametros.sql.',
          'A vinculacao da view ja foi ampliada no ambiente conferido; nao repetir SQL. Backup anterior separado nos artefatos.' if view_applied else 'A view base requer ampliacao da vinculacao conforme SQL preparado; backup anterior separado nos artefatos.',
          'Nenhum frete foi preenchido para testar; leituras reais e testes locais com dados sinteticos.',
          'Cadastros de parametros atuais permanecem separados do motor de despesas/comissoes existente.',
          'Esta entrega oferece preenchimento no Portal; importacao de planilha nao foi incluida.'])
    files['api_zootecnico/parametros_cfop/manifesto-fretes.json']=json.dumps(manifest,ensure_ascii=False,indent=2).encode('utf-8')
    (out/'manifesto.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    folder=out/'pacote-completo'
    for name,data in files.items():
        target=folder.joinpath(*PurePosixPath(name).parts);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    target=out/'api_zootecnico_completo_fretes_operacionais.zip'
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
        for name,data in sorted(files.items()):z.writestr(name,data)
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
        docker=z.read('api_zootecnico/Dockerfile.zootecnico')
        assert docker.index(b'COPY API/api_zootecnico/parametros_cfop ./parametros_cfop')<docker.index(b'RUN python -c')
        assert b'COPY API/api_zootecnico/bi_generic ./bi_generic' in docker
        for c in changes:assert hashlib.sha256(z.read('api_zootecnico/'+c['caminho'])).hexdigest()==c['sha256_depois']
    print(json.dumps(dict(zip=str(target),arquivos=len(files),integridade='OK'),ensure_ascii=True))


if __name__=='__main__':main()
