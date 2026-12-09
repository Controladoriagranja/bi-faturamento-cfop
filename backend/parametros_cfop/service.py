"""Registro oficial atual com auditoria transacional de cada inclusão/edição."""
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
from .catalog import REGISTRY, validate, natural_key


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


def list_rows(conn, slug, day, search, page, size):
    spec = spec_for(slug)
    # Identificadores vêm exclusivamente do catálogo estático; valores usam binds.
    table = 'comercial.' + spec['table']
    text_fields = [f['name'] for f in spec['fields'] if f['kind'] not in ('number', 'money', 'percent', 'integer')]
    where = 'vigencia_fim IS NULL'
    args = []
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
    key = natural_key(spec, data)
    table = 'comercial.' + spec['table']
    conn.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))', [table + ':' + key])
    current = conn.execute(f'SELECT * FROM {table} WHERE chave=%s AND vigencia_fim IS NULL FOR UPDATE', [key]).fetchone()
    old = None
    columns = [f['name'] for f in spec['fields']]
    if record_id:
        old = conn.execute(f'SELECT * FROM {table} WHERE id=%s FOR UPDATE', [record_id]).fetchone()
        if not old:
            raise HTTPException(404, 'Registro nao encontrado.')
        if old['chave'] != key:
            raise HTTPException(422, 'Identificadores nao podem ser trocados. Cadastre uma nova chave.')
        if old['vigencia_fim'] is not None or not current or current['id'] != old['id']:
            raise HTTPException(409, 'Este registro nao e o cadastro atual. Atualize a consulta.')
        if old['versao'] != payload.versao_esperada:
            raise HTTPException(409, 'O registro foi alterado. Atualize a consulta antes de salvar.')
        assignments = ', '.join(c+'=%s' for c in columns)
        row = conn.execute(f'UPDATE {table} SET {assignments}, versao=versao+1, criado_por=%s, criado_em=clock_timestamp(), motivo=%s WHERE id=%s RETURNING *', [data[c] for c in columns] + [actor, payload.motivo.strip(), record_id]).fetchone()
    else:
        if payload.versao_esperada is not None:
            raise HTTPException(422, 'Novo cadastro nao deve informar versao anterior.')
        if current:
            raise HTTPException(409, 'A chave ja existe. Consulte o registro e use Editar.')
        # Colunas de vigencia preexistentes ficam como metadados internos.
        # O cadastro oficial e o registro aberto, independente da data.
        version = conn.execute(f'SELECT COALESCE(max(versao),0)+1 AS n FROM {table} WHERE chave=%s', [key]).fetchone()['n']
        cols = ['id', 'chave', 'versao', 'vigencia_inicio', 'criado_por', 'motivo'] + columns
        vals = [uuid4(), key, version, date.today(), actor, payload.motivo.strip()] + [data[c] for c in columns]
        row = conn.execute(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join(['%s']*len(cols))}) RETURNING *", vals).fetchone()
    conn.execute('INSERT INTO comercial.cfop_param_evento(cadastro,registro_id,usuario_id,motivo,antes,depois) VALUES (%s,%s,%s,%s,%s,%s)', [slug, row['id'], actor, payload.motivo.strip(), Jsonb(serial(old)) if old else None, Jsonb(serial(row))])
    return serial(row)
