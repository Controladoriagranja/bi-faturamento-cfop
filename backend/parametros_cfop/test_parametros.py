"""Verificações rápidas, sem rede e sem conexão PostgreSQL.

O substituto de HTTPException permite testar o serviço neste ambiente sem
FastAPI. Não substitui testes HTTP nem testes transacionais no PostgreSQL.
"""
import sys
import types
import unittest
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import patch

try:
    import fastapi
except ImportError:
    fastapi = types.ModuleType('fastapi')
    class HTTPException(Exception):
        def __init__(self, status_code, detail):
            self.status_code, self.detail = status_code, detail
            super().__init__(detail)
    fastapi.HTTPException = HTTPException
    sys.modules['fastapi'] = fastapi

from .catalog import validate, CATALOG, REGISTRY, ddl
from .service import save, natural_key, serial


class Result:
    def __init__(self, one=None, many=None):
        self.one, self.many = one, many
    def fetchone(self): return self.one
    def fetchall(self): return self.many or []


class Connection:
    def __init__(self, existing=None):
        self.existing = existing
        self.statements = []
    def execute(self, sql, params):
        self.statements.append((sql, params))
        if 'WHERE id=%s FOR UPDATE' in sql:
            return Result(self.existing)
        if 'WHERE chave=%s AND vigencia_fim IS NULL FOR UPDATE' in sql:
            return Result(self.existing)
        if 'COALESCE(max(versao)' in sql:
            return Result(dict(n=1))
        if sql.startswith('INSERT INTO comercial.cfop_param_produto_familia'):
            names = sql.split('(',1)[1].split(')',1)[0].replace(' ','').split(',')
            return Result(dict(zip(names, params),vigencia_fim=None))
        if sql.startswith('UPDATE') and 'RETURNING *' in sql:
            row=dict(self.existing)
            row.update(produto=params[0],familia=params[1],versao=self.existing['versao']+1,criado_por=params[2],motivo=params[3])
            return Result(row)
        return Result()


class ParameterTests(unittest.TestCase):
    def setUp(self):
        self.start = max(date(2026,12,20), date.today()+timedelta(days=2))
        self.spec = REGISTRY['produto_familia']
        self.data = dict(produto='00127',familia='Peito')
    def payload(self, **kw):
        values=dict(dados=self.data,vigencia_inicio=self.start,motivo='Cadastro conferido',versao_esperada=None)
        values.update(kw)
        return SimpleNamespace(**values)
    def old(self):
        return dict(id=uuid4(),chave=natural_key(self.spec,self.data),versao=1,vigencia_inicio=self.start,
                    vigencia_fim=None,produto='00127',familia='Peito')
    def test_codes_and_zero_are_preserved(self):
        self.assertEqual(validate('condicao_pagamento',dict(codigo='0001',dias='0'))['codigo'],'0001')
        self.assertNotEqual(natural_key(self.spec,self.data),natural_key(self.spec,dict(produto='127',familia='Peito')))
    def test_missing_differs_from_confirmed_zero(self):
        v=validate('estado',dict(uf='mg',descricao='Minas',frete_kg='',comissao='0'))
        self.assertIsNone(v['frete_kg']);self.assertEqual(v['comissao'],Decimal(0));self.assertEqual(v['uf'],'MG')
    def test_reject_non_finite_float_negative_and_excess_precision(self):
        for value in ['NaN','Infinity','-0.1','0.12345678901',0.3,True]:
            with self.subTest(value=value),self.assertRaises(ValueError):
                validate('condicao_pagamento',dict(codigo='01',dias=value))
    def test_money_trailing_database_zeros(self):
        self.assertEqual(validate('pallet_valor',dict(codigo='PADRAO',valor='100.1200000000'))['valor'],Decimal('100.12'))
        with self.assertRaises(ValueError):validate('pallet_valor',dict(codigo='P',valor='100.121'))
    def test_percent_and_fields(self):
        with self.assertRaises(ValueError):validate('aliquota',dict(tributo='T',percentual='101'))
        with self.assertRaises(ValueError):validate('produto_familia',dict(self.data,injetado='x'))
    def test_calendar(self):
        clean=validate('calendario_folha',dict(competencia='2027-02',dias_uteis='29',domingos_feriados='99',dias_periodo='28'))
        self.assertEqual(clean['dias_uteis'],20);self.assertEqual(clean['domingos_feriados'],4)
        with self.assertRaises(ValueError):validate('calendario_folha',dict(competencia='2027-02',dias_periodo='29'))
    def test_create_writes_audit_with_actor(self):
        conn=Connection();row=save(conn,'produto_familia',self.payload(),36)
        self.assertEqual(row['produto'],'00127');self.assertEqual(row['criado_por'],36)
        self.assertEqual(sum('INSERT INTO comercial.cfop_param_evento' in q for q,_ in conn.statements),1)
    def test_duplicate_key_rejected(self):
        with self.assertRaises(fastapi.HTTPException) as e:save(Connection(self.old()),'produto_familia',self.payload(),36)
        self.assertEqual(e.exception.status_code,409)
    def test_version_conflict_has_no_mutations(self):
        old=self.old();conn=Connection(old)
        with self.assertRaises(fastapi.HTTPException) as e:save(conn,'produto_familia',self.payload(versao_esperada=7),36,old['id'])
        self.assertEqual(e.exception.status_code,409)
        self.assertFalse(any(q.startswith(('INSERT','UPDATE')) for q,_ in conn.statements))
    def test_edit_updates_official_record_and_logs_old_value(self):
        old=self.old();conn=Connection(old)
        row=save(conn,'produto_familia',self.payload(versao_esperada=1,dados=dict(produto='00127',familia='Nova familia')),36,old['id'])
        self.assertEqual(row['versao'],2);self.assertEqual(row['id'],str(old['id']))
        self.assertEqual(row['familia'],'Nova familia')
        self.assertFalse(any('SET vigencia_fim=' in q for q,_ in conn.statements))
        self.assertEqual(conn.statements[-1][1][4].obj['familia'],'Peito')
    def test_request_date_does_not_schedule_or_block_edit(self):
        old=self.old();conn=Connection(old)
        row=save(conn,'produto_familia',self.payload(versao_esperada=1,vigencia_inicio=date(2020,1,1)),36,old['id'])
        self.assertEqual(row['vigencia_inicio'],self.start.isoformat())
    def test_changed_key_rejected(self):
        old=self.old()
        with self.assertRaises(fastapi.HTTPException):save(Connection(old),'produto_familia',self.payload(versao_esperada=1,dados=dict(produto='127',familia='P')),36,old['id'])
    def test_decimal_serialization_is_lossless(self):
        self.assertEqual(serial(Decimal('0.1234567890')),'0.1234567890')
    def test_migration_only_new_objects(self):
        sql=ddl()
        self.assertEqual(len(CATALOG),21)
        self.assertEqual(sql.count('CREATE TABLE comercial.'),22)
        self.assertEqual(sql.count('CREATE TRIGGER'),21)
        self.assertNotIn('DROP ',sql);self.assertNotIn('ALTER TABLE',sql)
        self.assertIn('$query$SELECT EXISTS',sql)


if __name__ == '__main__':
    unittest.main()
