"""Gera artefatos locais; não conecta ao banco nem executa a migração."""
import argparse
import ast
import difflib
import hashlib
import json
from pathlib import Path
import zipfile
from .catalog import CATALOG, ddl


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--api-base', type=Path, required=True)
    parser.add_argument('--central', type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    output = root / 'artifacts' / 'parametros-cfop-20261209'
    output.mkdir(parents=True, exist_ok=True)
    sql_dir = Path(__file__).parent / 'sql'
    sql_dir.mkdir(exist_ok=True)
    migration = sql_dir / '001_criar_parametros.sql'
    migration.write_text(ddl(), encoding='utf-8')
    client_catalog = [{k: v for k, v in c.items() if k != 'table'} for c in CATALOG]
    (root / 'assets/js/parametros-cfop-catalog.js').write_text(
        '// Gerado a partir de backend/parametros_cfop/catalog.py; somente metadados.\n'
        'window.CFOP_PARAM_CATALOG = ' + json.dumps(client_catalog, ensure_ascii=False, indent=2) + ';\n', encoding='utf-8')

    with zipfile.ZipFile(args.api_base) as source:
        main_path = 'api_zootecnico/servico_zootecnico.py'
        original = source.read(main_path)
        if b'criar_router_parametros_cfop' in original:
            raise ValueError('A base já registra o módulo. Não aplicar registro duplicado.')
        # Preserva literalmente todos os bytes do arquivo-base.
        addition = (b'\r\n\r\n# Parametros CFOP: modulo independente, sem alterar os BIs atuais.\r\n'
                    b'from parametros_cfop.routes import criar_router_parametros_cfop\r\n'
                    b'app.include_router(criar_router_parametros_cfop(banco))\r\n')
        modified = original + addition
        ast.parse(modified.decode('utf-8-sig'))
        docker_original = source.read('api_zootecnico/Dockerfile.zootecnico')
        docker_line = b'COPY API/api_zootecnico/parametros_cfop ./parametros_cfop'
        check = b'RUN python -c "from servico_zootecnico import app; assert app.routes"'
        if docker_original.count(check) != 1:
            raise ValueError('Dockerfile mudou: conferir a copia do modulo antes da validacao de importacao.')
        docker_modified = docker_original.replace(check, docker_line + b'\r\n' + check)
    backup = output / 'backup-api14'
    backup.mkdir(exist_ok=True)
    (backup / 'servico_zootecnico.py').write_bytes(original)
    (backup / 'Dockerfile.zootecnico').write_bytes(docker_original)
    files = {'servico_zootecnico.py': modified, 'Dockerfile.zootecnico': docker_modified}
    for name in ['__init__.py', 'catalog.py', 'service.py', 'routes.py', 'sql/001_criar_parametros.sql']:
        data = (Path(__file__).parent / name).read_bytes()
        if name.endswith('.py'):
            ast.parse(data.decode('utf-8-sig'))
        files['parametros_cfop/' + name] = data
    manifest = dict(
        base_zip=args.api_base.name, base_sha256=digest(args.api_base.read_bytes()),
        pasta_destino='Raiz da API do Anderson, onde está servico_zootecnico.py',
        banco_alterado=False, deploy_executado=False, dados_importados=False,
        modo='registro_atual_com_auditoria', integrado_calculo_atual=False,
        arquivo_compartilhado=dict(caminho='servico_zootecnico.py', sha256_original=digest(original),
                                  alteracao='Somente acrescenta import e include_router ao final. Não substituir sobre outra base sem comparar.'),
        variaveis_novas={'PARAMETROS_CFOP_WRITE_DATABASE_URL':'DSN secreto de escrita no bi_granja, configurar somente no servidor; sem fallback.'},
        permissoes_central=['comercial.parametros.consultar','comercial.parametros.editar'],
        pendencias=['As 16 tabelas já existem no ambiente conferido. Não repetir SQL de criação nelas. O SQL acompanha apenas para novas instalações.',
                    'Configurar conexão de escrita e acessos às novas tabelas.',
                    'Aplicar ajuste de reconhecimento das operações na CENTRAL e conceder individualmente.',
                    'Confirmar encaminhamento GET/POST/PUT do prefixo /api/comercial/parametros-cfop pelo Worker.',
                    'Homologar HTTP e transações no ambiente de integração antes de produção.',
                    'Carga inicial autorizada é uma operação separada do pacote; o serviço não importa Excel.',
                    'Integrar os consumidores de cálculo em etapa posterior; relatórios atuais não usam estas tabelas.'],
        dockerfile=dict(caminho='Dockerfile.zootecnico', sha256_original=digest(docker_original),
                        alteracao='Acrescenta COPY da pasta parametros_cfop antes do RUN de validacao de importacao.'),
        arquivos=[dict(caminho=name, acao='substituir' if name in ('servico_zootecnico.py','Dockerfile.zootecnico') else 'adicionar', sha256=digest(data)) for name,data in files.items()])
    manifest_data = json.dumps(manifest, ensure_ascii=False, indent=2).encode('utf-8')
    (output / 'manifesto.json').write_bytes(manifest_data)
    with zipfile.ZipFile(output / 'api_anderson_parametros_cfop.zip', 'w', zipfile.ZIP_DEFLATED) as target:
        for name, data in files.items():
            target.writestr(name, data)
        target.writestr('parametros_cfop/manifesto.json', manifest_data)
    (output / 'registro-router.patch').write_text(''.join(difflib.unified_diff(
        original.decode('utf-8-sig').splitlines(True), modified.decode('utf-8-sig').splitlines(True),
        fromfile='a/servico_zootecnico.py', tofile='b/servico_zootecnico.py')),encoding='utf-8')

    if args.central:
        patches=[]
        for name in ['api/operation_permissions.py', 'index.html']:
            original_text=(args.central/name).read_text(encoding='utf-8-sig')
            if name.endswith('.py'):
                old='frozenset({"comercial.frete.editar", "usuarios.gerenciar"})'
                new='frozenset({"comercial.frete.editar", "usuarios.gerenciar", "comercial.parametros.consultar", "comercial.parametros.editar"})'
                if original_text.count(old)!=1:
                    raise ValueError('A CENTRAL mudou. Rever manualmente o catálogo de operações.')
                updated=original_text.replace(old,new)
                ast.parse(updated)
            else:
                anchor='    <input type="checkbox" data-operation-permission="comercial.frete.editar" style="width:16px;height:16px;accent-color:#e54837"> Editar fretes\n  </label>'
                if original_text.count(anchor)!=2:
                    raise ValueError('A tela de usuários CENTRAL mudou. Rever os dois formulários.')
                new=anchor+'\n  <label style="display:flex;align-items:center;gap:10px;font-size:13px;cursor:pointer">\n    <input type="checkbox" data-operation-permission="comercial.parametros.consultar"> Consultar parâmetros CFOP\n  </label>\n  <label style="display:flex;align-items:center;gap:10px;font-size:13px;cursor:pointer">\n    <input type="checkbox" data-operation-permission="comercial.parametros.editar"> Editar parâmetros CFOP (inclui consulta)\n  </label>'
                updated=original_text.replace(anchor,new)
            patches.extend(difflib.unified_diff(original_text.splitlines(True),updated.splitlines(True),fromfile='a/'+name,tofile='b/'+name))
        (output/'central-permissoes.patch').write_text(''.join(patches),encoding='utf-8')
    print(json.dumps(dict(zip=str(output/'api_anderson_parametros_cfop.zip'), sql=str(migration),tabelas=16,gravacao_banco=False),ensure_ascii=True))


if __name__ == '__main__':
    main()
