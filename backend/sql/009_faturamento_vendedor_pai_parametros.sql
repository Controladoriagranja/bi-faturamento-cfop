-- Vinculo oficial: Despesas / Comissao por vendedor / Vendedor pai.
-- Sem filtro de data. Cadastro atual prevalece; legado somente quando nao ha parametro.
-- Preserva as unidades fixas 180 e 102 e bloqueia indicadores com vinculo ambiguo.
BEGIN;
CREATE OR REPLACE VIEW comercial.vw_vinculo_vendedor_pai_atual AS
WITH parametros AS (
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
LEFT JOIN legado g ON g.vendedor=c.vendedor;

CREATE OR REPLACE VIEW comercial.vw_nf_por_vendedor_pai_faturamento AS
WITH itens AS (
         SELECT NULLIF(btrim(vw_faturamento_vendedor_pai_itens.unidade_documento), ''::text) AS unidade_documento,
            NULLIF(btrim(vw_faturamento_vendedor_pai_itens.serie), ''::text) AS serie,
            NULLIF(btrim(vw_faturamento_vendedor_pai_itens.nota_numero), ''::text) AS nota_numero,
            vw_faturamento_vendedor_pai_itens.data,
                CASE
                    WHEN NULLIF(btrim(vw_faturamento_vendedor_pai_itens.vendedor), ''::text) IS NULL THEN NULL::text
                    ELSE COALESCE(NULLIF(ltrim(btrim(vw_faturamento_vendedor_pai_itens.vendedor), '0'::text), ''::text), '0'::text)
                END AS vendedor,
            NULLIF(btrim(vw_faturamento_vendedor_pai_itens.produto), ''::text) AS produto,
            vw_faturamento_vendedor_pai_itens.peso,
            vw_faturamento_vendedor_pai_itens.valor_total_faturado,
            vw_faturamento_vendedor_pai_itens.carregado_em
           FROM comercial.vw_faturamento_vendedor_pai_itens
        ), notas AS (
         SELECT itens.unidade_documento,
            itens.serie,
            itens.nota_numero,
            min(itens.data) AS data,
                CASE
                    WHEN count(DISTINCT itens.vendedor) = 1 THEN min(itens.vendedor)
                    ELSE NULL::text
                END AS vendedor,
            count(DISTINCT itens.vendedor) AS vendedores_distintos,
            count(DISTINCT itens.data) AS datas_distintas,
            count(DISTINCT itens.produto) AS qtde_produtos_distintos,
            COALESCE(sum(itens.peso), 0::numeric) AS peso_total_nf,
            COALESCE(sum(itens.valor_total_faturado), 0::numeric) AS valor_total_nf,
            count(*) AS qtde_itens,
            max(itens.carregado_em) AS carregado_em
           FROM itens
          GROUP BY itens.unidade_documento, itens.serie, itens.nota_numero
        )
 SELECT jsonb_build_array(n.unidade_documento, n.serie, n.nota_numero)::text AS chave_nf,
    n.data,
    n.unidade_documento,
    n.serie,
    n.nota_numero,
    n.vendedor,
        CASE
            WHEN ltrim(btrim(n.unidade_documento), '0'::text) = '180'::text THEN 'CD Ribeirão das Neves'::text
            WHEN ltrim(btrim(n.unidade_documento), '0'::text) = '102'::text THEN 'Januária'::text
            ELSE COALESCE(NULLIF(btrim(g.vendedor_pai), ''::text), 'Não classificado'::text)
        END AS vendedor_pai,
    n.qtde_produtos_distintos,
    n.peso_total_nf,
    n.valor_total_nf,
    n.qtde_itens,
    n.carregado_em,
    n.vendedores_distintos > 1 OR n.datas_distintas > 1 OR n.unidade_documento IS NULL OR n.serie IS NULL OR n.nota_numero IS NULL OR n.data IS NULL OR (ltrim(btrim(n.unidade_documento),'0') NOT IN ('180','102') AND coalesce(g.conflito,false)) AS divergencia_nf
   FROM notas n
     LEFT JOIN comercial.vw_vinculo_vendedor_pai_atual g ON g.vendedor = n.vendedor;
COMMIT;
