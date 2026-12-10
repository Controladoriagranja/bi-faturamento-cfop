"""SQL do vinculo oficial de vendedor-pai, sem alterar regras de faturamento."""

MAPPING_VIEW='comercial.vw_vinculo_vendedor_pai_atual'
NOTE_VIEW='comercial.vw_nf_por_vendedor_pai_faturamento'

MAPPING_SQL="""WITH parametros AS (
 SELECT coalesce(nullif(ltrim(btrim(vendedor),'0'),''),'0') AS vendedor,
        count(DISTINCT nullif(btrim(vendedor_pai),'')) AS grupos,
        min(nullif(btrim(vendedor_pai),'')) AS vendedor_pai
 FROM comercial.cfop_param_comissao_vendedor
 WHERE vigencia_fim IS NULL AND nullif(btrim(vendedor),'') IS NOT NULL
 GROUP BY 1
), legado AS (
 SELECT coalesce(nullif(ltrim(btrim(vendedor),'0'),''),'0') AS vendedor,
        count(DISTINCT nullif(btrim(vendedor_pai),'')) AS grupos,
        min(nullif(btrim(vendedor_pai),'')) AS vendedor_pai
 FROM comercial.vendedor_grupo
 WHERE nullif(btrim(vendedor),'') IS NOT NULL
 GROUP BY 1
), codigos AS (
 SELECT vendedor FROM parametros UNION SELECT vendedor FROM legado
)
SELECT c.vendedor,
 CASE WHEN p.vendedor IS NOT NULL THEN CASE WHEN p.grupos=1 THEN p.vendedor_pai END
      WHEN g.grupos=1 THEN g.vendedor_pai END AS vendedor_pai,
 CASE WHEN p.vendedor IS NOT NULL THEN 'PARAMETRO_ATUAL'
      ELSE 'LEGADO_SEM_PARAMETRO' END::text AS origem_vinculo,
 CASE WHEN p.vendedor IS NOT NULL THEN p.grupos<>1 ELSE coalesce(g.grupos>1,false) END AS conflito
FROM codigos c
LEFT JOIN parametros p ON p.vendedor=c.vendedor
LEFT JOIN legado g ON g.vendedor=c.vendedor"""


def note_sql(original):
    old='LEFT JOIN comercial.vendedor_grupo g ON g.vendedor = n.vendedor'
    if original.count(old)!=1:
        raise ValueError('A definicao atual do faturamento mudou; rever antes de substituir.')
    changed=original.replace(old,'LEFT JOIN '+MAPPING_VIEW+' g ON g.vendedor = n.vendedor')
    old_flag='n.data IS NULL AS divergencia_nf'
    if changed.count(old_flag)!=1:
        raise ValueError('A auditoria de NFs mudou; rever antes de substituir.')
    changed=changed.replace(old_flag,"n.data IS NULL OR (ltrim(btrim(n.unidade_documento),'0') NOT IN ('180','102') AND coalesce(g.conflito,false)) AS divergencia_nf")
    return changed.strip().rstrip(';')


def ddl(original):
    return ('-- Vinculo oficial: Despesas / Comissao por vendedor / Vendedor pai.\n'
            '-- Sem filtro de data. Cadastro atual prevalece; legado somente quando nao ha parametro.\n'
            '-- Preserva as unidades fixas 180 e 102 e bloqueia indicadores com vinculo ambiguo.\n'
            'BEGIN;\nCREATE OR REPLACE VIEW '+MAPPING_VIEW+' AS\n'+MAPPING_SQL+';\n\n'
            'CREATE OR REPLACE VIEW '+NOTE_VIEW+' AS\n'+note_sql(original)+';\nCOMMIT;\n')
