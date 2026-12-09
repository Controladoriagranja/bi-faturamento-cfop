-- Proposta: executar somente após revisão e backup. Não altera tabelas atuais.

-- Vigências usam intervalo [início, fim): o fim não pertence ao período.

BEGIN;

CREATE FUNCTION comercial.cfop_param_validar_vigencia() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE conflito boolean;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended(TG_TABLE_SCHEMA || '.' || TG_TABLE_NAME || ':' || NEW.chave, 0));
 EXECUTE format($query$SELECT EXISTS (SELECT 1 FROM %I.%I WHERE chave=$1 AND id<>$2 AND daterange(vigencia_inicio,vigencia_fim,'[)') && daterange($3,$4,'[)'))$query$, TG_TABLE_SCHEMA, TG_TABLE_NAME)
 INTO conflito USING NEW.chave, NEW.id, NEW.vigencia_inicio, NEW.vigencia_fim;
 IF conflito THEN RAISE EXCEPTION 'Vigências conflitantes para a mesma chave' USING ERRCODE='23505'; END IF;
 RETURN NEW;
END; $$;

CREATE TABLE comercial.cfop_param_produto_familia (
 id uuid PRIMARY KEY, chave text NOT NULL, versao integer NOT NULL CHECK (versao>0),
 vigencia_inicio date NOT NULL, vigencia_fim date, criado_por bigint NOT NULL, criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),
 motivo text NOT NULL, produto text NOT NULL,
 familia text NOT NULL,
 CHECK (vigencia_fim IS NULL OR vigencia_fim > vigencia_inicio), UNIQUE(chave,versao)
);

CREATE INDEX ON comercial.cfop_param_produto_familia (chave,vigencia_inicio);

CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_produto_familia FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia();

CREATE TABLE comercial.cfop_param_condicao_pagamento (
 id uuid PRIMARY KEY, chave text NOT NULL, versao integer NOT NULL CHECK (versao>0),
 vigencia_inicio date NOT NULL, vigencia_fim date, criado_por bigint NOT NULL, criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),
 motivo text NOT NULL, codigo text NOT NULL,
 dias numeric(28,10) NOT NULL CHECK (dias >= 0),
 CHECK (vigencia_fim IS NULL OR vigencia_fim > vigencia_inicio), UNIQUE(chave,versao)
);

CREATE INDEX ON comercial.cfop_param_condicao_pagamento (chave,vigencia_inicio);

CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_condicao_pagamento FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia();

CREATE TABLE comercial.cfop_param_cidade_regiao (
 id uuid PRIMARY KEY, chave text NOT NULL, versao integer NOT NULL CHECK (versao>0),
 vigencia_inicio date NOT NULL, vigencia_fim date, criado_por bigint NOT NULL, criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),
 motivo text NOT NULL, cidade text NOT NULL,
 regiao text NOT NULL,
 CHECK (vigencia_fim IS NULL OR vigencia_fim > vigencia_inicio), UNIQUE(chave,versao)
);

CREATE INDEX ON comercial.cfop_param_cidade_regiao (chave,vigencia_inicio);

CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_cidade_regiao FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia();

CREATE TABLE comercial.cfop_param_folha_vendedor (
 id uuid PRIMARY KEY, chave text NOT NULL, versao integer NOT NULL CHECK (versao>0),
 vigencia_inicio date NOT NULL, vigencia_fim date, criado_por bigint NOT NULL, criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),
 motivo text NOT NULL, vendedor text NOT NULL,
 nome text NOT NULL,
 vendedor_pai text,
 superior_1 text,
 superior_2 text,
 superior_3 text,
 salario numeric(28,10) NOT NULL CHECK (salario >= 0),
 premio numeric(28,10) NOT NULL CHECK (premio >= 0),
 comissao numeric(28,10) NOT NULL CHECK (comissao >= 0) CHECK (comissao <= 100),
 adicional_rca numeric(28,10) NOT NULL CHECK (adicional_rca >= 0) CHECK (adicional_rca <= 100),
 CHECK (vigencia_fim IS NULL OR vigencia_fim > vigencia_inicio), UNIQUE(chave,versao)
);

CREATE INDEX ON comercial.cfop_param_folha_vendedor (chave,vigencia_inicio);

CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_folha_vendedor FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia();

CREATE TABLE comercial.cfop_param_calendario_folha (
 id uuid PRIMARY KEY, chave text NOT NULL, versao integer NOT NULL CHECK (versao>0),
 vigencia_inicio date NOT NULL, vigencia_fim date, criado_por bigint NOT NULL, criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),
 motivo text NOT NULL, competencia text NOT NULL,
 dias_uteis numeric(28,10) NOT NULL CHECK (dias_uteis >= 0) CHECK (dias_uteis = trunc(dias_uteis)),
 domingos_feriados numeric(28,10) NOT NULL CHECK (domingos_feriados >= 0) CHECK (domingos_feriados = trunc(domingos_feriados)),
 dias_periodo numeric(28,10) NOT NULL CHECK (dias_periodo >= 0) CHECK (dias_periodo = trunc(dias_periodo)),
 CHECK (vigencia_fim IS NULL OR vigencia_fim > vigencia_inicio), UNIQUE(chave,versao)
);

CREATE INDEX ON comercial.cfop_param_calendario_folha (chave,vigencia_inicio);

CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_calendario_folha FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia();

CREATE TABLE comercial.cfop_param_estado (
 id uuid PRIMARY KEY, chave text NOT NULL, versao integer NOT NULL CHECK (versao>0),
 vigencia_inicio date NOT NULL, vigencia_fim date, criado_por bigint NOT NULL, criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),
 motivo text NOT NULL, uf text NOT NULL,
 descricao text NOT NULL,
 frete_kg numeric(28,10) CHECK (frete_kg >= 0),
 comissao numeric(28,10) CHECK (comissao >= 0) CHECK (comissao <= 100),
 CHECK (vigencia_fim IS NULL OR vigencia_fim > vigencia_inicio), UNIQUE(chave,versao)
);

CREATE INDEX ON comercial.cfop_param_estado (chave,vigencia_inicio);

CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_estado FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia();

CREATE TABLE comercial.cfop_param_comissao_vendedor (
 id uuid PRIMARY KEY, chave text NOT NULL, versao integer NOT NULL CHECK (versao>0),
 vigencia_inicio date NOT NULL, vigencia_fim date, criado_por bigint NOT NULL, criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),
 motivo text NOT NULL, vendedor text NOT NULL,
 nome text NOT NULL,
 comissao numeric(28,10) NOT NULL CHECK (comissao >= 0) CHECK (comissao <= 100),
 canal text NOT NULL,
 vendedor_pai text NOT NULL,
 CHECK (vigencia_fim IS NULL OR vigencia_fim > vigencia_inicio), UNIQUE(chave,versao)
);

CREATE INDEX ON comercial.cfop_param_comissao_vendedor (chave,vigencia_inicio);

CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_comissao_vendedor FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia();

CREATE TABLE comercial.cfop_param_comissao_cd (
 id uuid PRIMARY KEY, chave text NOT NULL, versao integer NOT NULL CHECK (versao>0),
 vigencia_inicio date NOT NULL, vigencia_fim date, criado_por bigint NOT NULL, criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),
 motivo text NOT NULL, unidade text NOT NULL,
 descricao text NOT NULL,
 comissao numeric(28,10) NOT NULL CHECK (comissao >= 0) CHECK (comissao <= 100),
 CHECK (vigencia_fim IS NULL OR vigencia_fim > vigencia_inicio), UNIQUE(chave,versao)
);

CREATE INDEX ON comercial.cfop_param_comissao_cd (chave,vigencia_inicio);

CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_comissao_cd FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia();

CREATE TABLE comercial.cfop_param_contrato (
 id uuid PRIMARY KEY, chave text NOT NULL, versao integer NOT NULL CHECK (versao>0),
 vigencia_inicio date NOT NULL, vigencia_fim date, criado_por bigint NOT NULL, criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),
 motivo text NOT NULL, alvo_tipo text NOT NULL,
 codigo text NOT NULL,
 nome text NOT NULL,
 financeiro numeric(28,10) CHECK (financeiro >= 0) CHECK (financeiro <= 100),
 logistico numeric(28,10) CHECK (logistico >= 0) CHECK (logistico <= 100),
 outros numeric(28,10) CHECK (outros >= 0) CHECK (outros <= 100),
 total_aplicado numeric(28,10) NOT NULL CHECK (total_aplicado >= 0) CHECK (total_aplicado <= 100),
 observacoes text,
 CHECK (vigencia_fim IS NULL OR vigencia_fim > vigencia_inicio), UNIQUE(chave,versao)
);

CREATE INDEX ON comercial.cfop_param_contrato (chave,vigencia_inicio);

CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_contrato FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia();

CREATE TABLE comercial.cfop_param_pallet_valor (
 id uuid PRIMARY KEY, chave text NOT NULL, versao integer NOT NULL CHECK (versao>0),
 vigencia_inicio date NOT NULL, vigencia_fim date, criado_por bigint NOT NULL, criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),
 motivo text NOT NULL, codigo text NOT NULL,
 valor numeric(28,10) NOT NULL CHECK (valor >= 0),
 CHECK (vigencia_fim IS NULL OR vigencia_fim > vigencia_inicio), UNIQUE(chave,versao)
);

CREATE INDEX ON comercial.cfop_param_pallet_valor (chave,vigencia_inicio);

CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_pallet_valor FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia();

CREATE TABLE comercial.cfop_param_pallet_cliente (
 id uuid PRIMARY KEY, chave text NOT NULL, versao integer NOT NULL CHECK (versao>0),
 vigencia_inicio date NOT NULL, vigencia_fim date, criado_por bigint NOT NULL, criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),
 motivo text NOT NULL, cliente text NOT NULL,
 nome text NOT NULL,
 CHECK (vigencia_fim IS NULL OR vigencia_fim > vigencia_inicio), UNIQUE(chave,versao)
);

CREATE INDEX ON comercial.cfop_param_pallet_cliente (chave,vigencia_inicio);

CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_pallet_cliente FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia();

CREATE TABLE comercial.cfop_param_subproduto (
 id uuid PRIMARY KEY, chave text NOT NULL, versao integer NOT NULL CHECK (versao>0),
 vigencia_inicio date NOT NULL, vigencia_fim date, criado_por bigint NOT NULL, criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),
 motivo text NOT NULL, produto text NOT NULL,
 descricao text NOT NULL,
 classificacao text NOT NULL,
 CHECK (vigencia_fim IS NULL OR vigencia_fim > vigencia_inicio), UNIQUE(chave,versao)
);

CREATE INDEX ON comercial.cfop_param_subproduto (chave,vigencia_inicio);

CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_subproduto FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia();

CREATE TABLE comercial.cfop_param_aliquota (
 id uuid PRIMARY KEY, chave text NOT NULL, versao integer NOT NULL CHECK (versao>0),
 vigencia_inicio date NOT NULL, vigencia_fim date, criado_por bigint NOT NULL, criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),
 motivo text NOT NULL, tributo text NOT NULL,
 percentual numeric(28,10) NOT NULL CHECK (percentual >= 0) CHECK (percentual <= 100),
 CHECK (vigencia_fim IS NULL OR vigencia_fim > vigencia_inicio), UNIQUE(chave,versao)
);

CREATE INDEX ON comercial.cfop_param_aliquota (chave,vigencia_inicio);

CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_aliquota FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia();

CREATE TABLE comercial.cfop_param_logistica_reversa (
 id uuid PRIMARY KEY, chave text NOT NULL, versao integer NOT NULL CHECK (versao>0),
 vigencia_inicio date NOT NULL, vigencia_fim date, criado_por bigint NOT NULL, criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),
 motivo text NOT NULL, unidade text NOT NULL,
 produto text NOT NULL,
 uf text NOT NULL,
 descricao text NOT NULL,
 valor_kg numeric(28,10) NOT NULL CHECK (valor_kg >= 0),
 CHECK (vigencia_fim IS NULL OR vigencia_fim > vigencia_inicio), UNIQUE(chave,versao)
);

CREATE INDEX ON comercial.cfop_param_logistica_reversa (chave,vigencia_inicio);

CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_logistica_reversa FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia();

CREATE TABLE comercial.cfop_param_descarga (
 id uuid PRIMARY KEY, chave text NOT NULL, versao integer NOT NULL CHECK (versao>0),
 vigencia_inicio date NOT NULL, vigencia_fim date, criado_por bigint NOT NULL, criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),
 motivo text NOT NULL, cliente text NOT NULL,
 nome text NOT NULL,
 valor_kg numeric(28,10) NOT NULL CHECK (valor_kg >= 0),
 CHECK (vigencia_fim IS NULL OR vigencia_fim > vigencia_inicio), UNIQUE(chave,versao)
);

CREATE INDEX ON comercial.cfop_param_descarga (chave,vigencia_inicio);

CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_descarga FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia();

CREATE TABLE comercial.cfop_param_evento (id bigserial PRIMARY KEY, cadastro text NOT NULL, registro_id uuid NOT NULL, usuario_id bigint NOT NULL, ocorrido_em timestamptz NOT NULL DEFAULT clock_timestamp(), motivo text NOT NULL, antes jsonb, depois jsonb NOT NULL);

COMMIT;
