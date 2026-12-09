"""Persistência isolada. Datas finais são exclusivas: [início, fim)."""
import hashlib
import json
import os
from datetime import date
from decimal import Decimal
from uuid import UUID, uuid4
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from fastapi import HTTPException
from .catalog import REGISTRY, validate


def cutoff():
    return date.fromisoformat(os.getenv('PARAMETROS_CFOP_INICIO', '2026-12-20'))


def spec_for(slug):
    if slug not in REGISTRY:
        raise HTTPException(404, 'Cadastro não encontrado.')
    return REGISTRY[slug]


def serial(value):
    if isinstance(value, dict):
        return {k: serial(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [serial(v) for v in value]
    if isinstance(value, (Decimal, UUID)):
        return str(value)
    if hasattr(value, 'isoformat'):
        return value.isoformat()
    return value


@contextmanager
def writer():
    dsn = os.getenv('PARAMETROS_CFOP_WRITE_DATABASE_URL')
    if not dsn:
        raise HTTPException(503, 'Conexão de escrita dos parâmetros não configurada na API.')
    with psycopg.connect(dsn, row_factory=dict_row, connect_timeout=5,
                         application_name='cfop_parametros',
                         options='-c statement_timeout=10000 -c lock_timeout=3000') as conn:
        yield conn


def natural_key(spec, data):
    parts = [str(data[f['name']]).strip().casefold() for f in spec['fields'] if f['key']]
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode('utf-8')).hexdigest()


def list_rows(conn, slug, day, search, page, size):
    spec = spec_for(slug)
    # Identificadores vêm exclusivamente do catálogo estático; valores usam binds.
    table = 'comercial.' + spec['table']
    text_fields = [f['name'] for f in spec['fields'] if f['kind'] not in ('number', 'money', 'percent', 'integer')]
    where = 'vigencia_inicio <= %s AND (vigencia_fim IS NULL OR vigencia_fim > %s)'
    args = [day, day]
    if search:
        where += ' AND (' + ' OR '.join(f'{f} ILIKE %s' for f in text_fields) + ')'
        escaped = search.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
        args += ['%' + escaped + '%'] * len(text_fields)
    total = conn.execute(f'SELECT count(*) AS n FROM {table} WHERE {where}', args).fetchone()['n']
    rows = conn.execute(f'SELECT * FROM {table} WHERE {where} ORDER BY chave, vigencia_inicio LIMIT %s OFFSET %s', args + [size, (page-1)*size]).fetchall()
    return serial(dict(dados=rows, total=total, pagina=page, tamanho=size))


def history(conn, slug, record_id):
    spec = spec_for(slug)
    table = 'comercial.' + spec['table']
    root = conn.execute(f'SELECT chave FROM {table} WHERE id=%s', [record_id]).fetchone()
    if not root:
        raise HTTPException(404, 'Registro não encontrado.')
    rows = conn.execute(f'SELECT * FROM {table} WHERE chave=%s ORDER BY vigencia_inicio DESC', [root['chave']]).fetchall()
    events = conn.execute('SELECT usuario_id, ocorrido_em, motivo, antes, depois FROM comercial.cfop_param_evento WHERE cadastro=%s AND registro_id = ANY(%s::uuid[]) ORDER BY ocorrido_em DESC, id DESC', [slug, [r['id'] for r in rows]]).fetchall()
    return serial(dict(versoes=rows, eventos=events))


def save(conn, slug, payload, actor, record_id=None):
    spec = spec_for(slug)
    try:
        data = validate(slug, payload.dados)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    start = payload.vigencia_inicio
    if start < max(cutoff(), date.today()):
        raise HTTPException(422, 'A vigência deve ser hoje ou futura e respeitar o início configurado.')
    key = natural_key(spec, data)
    table = 'comercial.' + spec['table']
    conn.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))', [table + ':' + key])
    old = None
    if record_id:
        old = conn.execute(f'SELECT * FROM {table} WHERE id=%s FOR UPDATE', [record_id]).fetchone()
        if not old:
            raise HTTPException(404, 'Registro não encontrado.')
        if old['versao'] != payload.versao_esperada:
            raise HTTPException(409, 'O registro foi alterado. Atualize a consulta antes de salvar.')
        if old['chave'] != key:
            raise HTTPException(422, 'Identificadores não podem ser trocados. Cadastre uma nova chave.')
        if old['vigencia_fim'] is not None:
            raise HTTPException(409, 'Edite a última vigência deste cadastro.')
        if start < old['vigencia_inicio'] or (start == old['vigencia_inicio'] and start <= date.today()):
            raise HTTPException(422, 'Para um cadastro já vigente, informe uma data posterior ao início atual.')
    elif payload.versao_esperada is not None:
        raise HTTPException(422, 'Novo cadastro não deve informar versão anterior.')
    existing = conn.execute(f'SELECT * FROM {table} WHERE chave=%s ORDER BY versao DESC FOR UPDATE', [key]).fetchall()
    if existing and not old:
        raise HTTPException(409, 'A chave já existe. Consulte sua vigência e use Editar.')
    if old and existing[0]['id'] != old['id']:
        raise HTTPException(409, 'Já existe uma versão mais recente. Atualize a consulta.')
    same_draft = old and start == old['vigencia_inicio']
    version = (existing[0]['versao'] + 1) if existing else 1
    columns = [f['name'] for f in spec['fields']]
    if same_draft:
        assignments = ', '.join(c+'=%s' for c in columns)
        row = conn.execute(f'UPDATE {table} SET {assignments}, versao=%s, criado_por=%s, criado_em=clock_timestamp(), motivo=%s WHERE id=%s RETURNING *', [data[c] for c in columns] + [version, actor, payload.motivo.strip(), record_id]).fetchone()
    else:
        if old:
            conn.execute(f'UPDATE {table} SET vigencia_fim=%s WHERE id=%s', [start, record_id])
        cols = ['id', 'chave', 'versao', 'vigencia_inicio', 'criado_por', 'motivo'] + columns
        vals = [uuid4(), key, version, start, actor, payload.motivo.strip()] + [data[c] for c in columns]
        row = conn.execute(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join(['%s']*len(cols))}) RETURNING *", vals).fetchone()
    conn.execute('INSERT INTO comercial.cfop_param_evento(cadastro,registro_id,usuario_id,motivo,antes,depois) VALUES (%s,%s,%s,%s,%s,%s)', [slug, row['id'], actor, payload.motivo.strip(), Jsonb(serial(old)) if old else None, Jsonb(serial(row))])
    return serial(row)
