"""Mescla a integracao de fretes na API fornecida, preservando os outros BIs."""
import ast
import hashlib
import json
import sys
from pathlib import Path, PurePosixPath
from zipfile import ZipFile, ZIP_DEFLATED


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main(source):
    root = Path(__file__).resolve().parents[2]
    out = root / 'artifacts/fob-parametros-20261210'
    out.mkdir(parents=True, exist_ok=True)
    source = Path(source)
    with ZipFile(source) as z:
        assert z.testzip() is None
        files = {}
        for info in z.infolist():
            if info.is_dir():
                continue
            name = PurePosixPath(info.filename)
            assert not name.is_absolute() and '..' not in name.parts
            assert name.parts[0] == 'api_zootecnico'
            assert info.filename not in files, 'Nome duplicado no ZIP de origem.'
            files[info.filename] = z.read(info)
    originals = dict(files)
    previous = root / 'artifacts/fretes-operacionais-20261209/api_zootecnico_completo_fretes_operacionais.zip'
    targets = ('master_data.py', 'feeding.py', 'costs_views.py')
    # Reaplica somente a integracao comprovada de frete manual, sem sobrescrever
    # alteracoes posteriores silenciosamente. Revisar o diff se a base mudar.
    with ZipFile(previous) as z:
        import difflib
        for target in targets:
            name = 'api_zootecnico/bi_generic/comparativo_fob/' + target
            old, desired = files[name], z.read(name)
            diff = list(difflib.unified_diff(old.decode('utf-8-sig').splitlines(), desired.decode('utf-8-sig').splitlines(), n=0))
            removed = [line[1:] for line in diff[2:] if line.startswith('-')]
            allowed = {
                'master_data.py': [
                    '    def __init__(self,rules,monthly=(),invoices=None,payroll=None):',
                    '        self.invoices=invoices or {};self.payroll=payroll or {}'],
                'feeding.py': ['    catalog=MasterCatalog(rules,monthly,invoices,payroll)'],
                'costs_views.py': ['                catalog=MasterCatalog(read_current(conn,data_inicio,data_fim),invoices=invoices)']
            }
            assert removed == allowed[target] or old == desired, 'Mudanca concorrente em ' + target
            files[name] = desired
        for name in ('parametros_cfop/fretes.py', 'parametros_cfop/routes.py',
                     'parametros_cfop/service.py', 'parametros_cfop/catalog.py',
                     'bi_generic/comparativo_fob/manual_freight.py'):
            assert files['api_zootecnico/' + name] == z.read('api_zootecnico/' + name), name + ' mudou; revisar.'

    files['api_zootecnico/parametros_cfop/fretes.py']=(root/'backend/parametros_cfop/fretes.py').read_bytes()
    files['api_zootecnico/bi_generic/comparativo_fob/manual_freight.py']=(root/'backend/fob/manual_freight.py').read_bytes()
    for target,local in {
        'parametros_cfop/catalog.py':'backend/parametros_cfop/catalog.py',
        'parametros_cfop/calendario.py':'backend/parametros_cfop/calendario.py',
        'bi_generic/comparativo_fob/official_parameters.py':'backend/fob/official_parameters.py',
        'bi_generic/comparativo_fob/official_formulas.json':'backend/fob/official_formulas.json',
        'bi_generic/comparativo_fob/feeding.py':'backend/modules/parametros_fob/feeding.py',
        'bi_generic/comparativo_fob/service.py':'backend/modules/parametros_fob/service.py',
    }.items():files['api_zootecnico/'+target]=(root/local).read_bytes()

    main_name = 'api_zootecnico/servico_zootecnico.py'
    for module, factory in [('parametros_cfop.routes', 'criar_router_parametros_cfop'),
                            ('parametros_cfop.fretes', 'criar_router_fretes_operacionais')]:
        statement = ('from ' + module + ' import ' + factory).encode()
        registration = ('app.include_router(' + factory + '(banco))').encode()
        if statement not in files[main_name]:
            files[main_name] += b'\r\n' + statement + b'\r\n' + registration + b'\r\n'
        assert files[main_name].count(statement) == 1
        assert files[main_name].count(registration) == 1

    docker_name = 'api_zootecnico/Dockerfile.zootecnico'
    copy = b'COPY API/api_zootecnico/parametros_cfop ./parametros_cfop'
    smoke = b'RUN python -c "from servico_zootecnico import app; assert app.routes"'
    assert files[docker_name].count(smoke) == 1
    if copy not in files[docker_name]:
        files[docker_name] = files[docker_name].replace(smoke, copy + b'\r\n' + smoke)
    assert files[docker_name].index(copy) < files[docker_name].index(smoke)
    assert files[main_name].startswith(originals[main_name])

    changes = []
    for name, data in files.items():
        if data != originals.get(name):
            if name.endswith('.py'):
                ast.parse(data.decode('utf-8-sig'), filename=name)
            changes.append(dict(arquivo=name, sha256_antes=sha(originals[name]) if name in originals else None, sha256_depois=sha(data)))
    assert len(changes) == 12, 'Quantidade inesperada de alteracoes.'
    manifest = dict(base=str(source), base_sha256=sha(source.read_bytes()),
                    arquivos_alterados=changes, arquivos_originais_preservados=sum(files.get(k)==v for k,v in originals.items()),
                    rotas=['/api/comercial/parametros-cfop', '/api/comercial/fretes-operacionais','/api/comercial/fretes-operacionais/diagnostico'],
                    banco_alterado=False, docker_executado=False, deploy_executado=False,
                    escopo_banco_alterado='Somente a geracao do ZIP; a preparacao autorizada abaixo ocorreu separadamente.',
                    preparacao_banco=dict(gestores_iniciais=9,folhas_com_regras_completadas=102,
                        calendario='seg-sex, referencia nacional e feriados locais; dias corridos explicitos preservados',
                        auditoria='comercial.cfop_param_evento',ator_tecnico=900000000006,
                        sql_aplicado='backend/sql/010_parametros_gestores_folha.sql',reexecutar_sql=False),
                    observacao='Comparativo opt-in parametros=atuais; demais BIs preservados. Gestores e calendario preparados no PostgreSQL com auditoria; nao repetir carga nem SQL. Leitura/escrita separadas. Escritor explicito FRETE_WRITE_DATABASE_URL ou PARAMETROS_CFOP_WRITE_DATABASE_URL; sem fallback de leitura. Diagnostico autenticado sem senhas, sem escrita.')
    files['api_zootecnico/manifesto-integracao-20261210.json'] = json.dumps(manifest, ensure_ascii=False, indent=2).encode()
    folder = out / 'pacote-completo'
    for name, data in files.items():
        target = folder.joinpath(*PurePosixPath(name).parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    target = out / 'api_zootecnico_completo_fob_parametros_gravacao_20261210.zip'
    with ZipFile(target, 'w', ZIP_DEFLATED) as z:
        for name, data in sorted(files.items()):
            z.writestr(name, data)
    with ZipFile(target) as z:
        assert z.testzip() is None
        for name, data in files.items():
            assert z.read(name) == data
    (out / 'manifesto.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(dict(zip=str(target), arquivos=len(files), alterados=len(changes), integridade='OK')))


if __name__ == '__main__':
    main(sys.argv[1])
