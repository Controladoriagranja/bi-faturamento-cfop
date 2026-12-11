-- Somente cinco novas tabelas de parâmetros; tabelas existentes são preservadas.

BEGIN;

SET LOCAL lock_timeout='3s';

CREATE TABLE IF NOT EXISTS comercial.cfop_param_cpv_produto (
id uuid PRIMARY KEY,chave text NOT NULL,versao integer NOT NULL CHECK(versao>0),
vigencia_inicio date NOT NULL,vigencia_fim date,criado_por bigint NOT NULL,
criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),motivo text NOT NULL,
produto text NOT NULL,descricao text NOT NULL,valor_kg numeric(38,20) NOT NULL CHECK (valor_kg>=0),competencia_origem text NOT NULL,origem text NOT NULL,tipo_origem text,producao_kg numeric(38,20),materia_prima_total numeric(38,20) CHECK (materia_prima_total>=0),embalagem_total numeric(38,20) CHECK (embalagem_total>=0),embalagem_kg numeric(38,20) CHECK (embalagem_kg>=0),transformacao_total numeric(38,20) CHECK (transformacao_total>=0),estoque_matriz_kg numeric(38,20),logistica_mp_total numeric(38,20) CHECK (logistica_mp_total>=0),manutencao_total numeric(38,20) CHECK (manutencao_total>=0),depreciacao_total numeric(38,20) CHECK (depreciacao_total>=0),UNIQUE(chave,versao),CHECK(vigencia_fim IS NULL OR vigencia_fim>vigencia_inicio));

CREATE INDEX IF NOT EXISTS cfop_param_cpv_produto_chave_inicio ON comercial.cfop_param_cpv_produto(chave,vigencia_inicio);

DO $$ BEGIN IF NOT EXISTS(SELECT 1 FROM pg_trigger WHERE tgrelid='comercial.cfop_param_cpv_produto'::regclass AND tgname='validar_vigencia') THEN
CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_cpv_produto FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia(); END IF; END $$;

DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='portal_bi_writer') THEN
GRANT SELECT,INSERT,UPDATE ON comercial.cfop_param_cpv_produto TO portal_bi_writer; END IF; END $$;

CREATE TABLE IF NOT EXISTS comercial.cfop_param_despesa_fechamento (
id uuid PRIMARY KEY,chave text NOT NULL,versao integer NOT NULL CHECK(versao>0),
vigencia_inicio date NOT NULL,vigencia_fim date,criado_por bigint NOT NULL,
criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),motivo text NOT NULL,
codigo text NOT NULL,descricao text NOT NULL,valor numeric(28,10) NOT NULL CHECK (valor>=0),competencia_origem text NOT NULL,origem text NOT NULL,UNIQUE(chave,versao),CHECK(vigencia_fim IS NULL OR vigencia_fim>vigencia_inicio));

CREATE INDEX IF NOT EXISTS cfop_param_despesa_fechamento_chave_inicio ON comercial.cfop_param_despesa_fechamento(chave,vigencia_inicio);

DO $$ BEGIN IF NOT EXISTS(SELECT 1 FROM pg_trigger WHERE tgrelid='comercial.cfop_param_despesa_fechamento'::regclass AND tgname='validar_vigencia') THEN
CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_despesa_fechamento FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia(); END IF; END $$;

DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='portal_bi_writer') THEN
GRANT SELECT,INSERT,UPDATE ON comercial.cfop_param_despesa_fechamento TO portal_bi_writer; END IF; END $$;

CREATE TABLE IF NOT EXISTS comercial.cfop_param_rendimento (
id uuid PRIMARY KEY,chave text NOT NULL,versao integer NOT NULL CHECK(versao>0),
vigencia_inicio date NOT NULL,vigencia_fim date,criado_por bigint NOT NULL,
criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),motivo text NOT NULL,
celula text NOT NULL,descricao text NOT NULL,valor numeric(38,20) NOT NULL CHECK (valor>=0),origem text NOT NULL,UNIQUE(chave,versao),CHECK(vigencia_fim IS NULL OR vigencia_fim>vigencia_inicio));

CREATE INDEX IF NOT EXISTS cfop_param_rendimento_chave_inicio ON comercial.cfop_param_rendimento(chave,vigencia_inicio);

DO $$ BEGIN IF NOT EXISTS(SELECT 1 FROM pg_trigger WHERE tgrelid='comercial.cfop_param_rendimento'::regclass AND tgname='validar_vigencia') THEN
CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_rendimento FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia(); END IF; END $$;

DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='portal_bi_writer') THEN
GRANT SELECT,INSERT,UPDATE ON comercial.cfop_param_rendimento TO portal_bi_writer; END IF; END $$;

CREATE TABLE IF NOT EXISTS comercial.cfop_param_formulacao (
id uuid PRIMARY KEY,chave text NOT NULL,versao integer NOT NULL CHECK(versao>0),
vigencia_inicio date NOT NULL,vigencia_fim date,criado_por bigint NOT NULL,
criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),motivo text NOT NULL,
celula text NOT NULL,descricao text NOT NULL,valor numeric(38,20) NOT NULL CHECK (valor>=0),origem text NOT NULL,UNIQUE(chave,versao),CHECK(vigencia_fim IS NULL OR vigencia_fim>vigencia_inicio));

CREATE INDEX IF NOT EXISTS cfop_param_formulacao_chave_inicio ON comercial.cfop_param_formulacao(chave,vigencia_inicio);

DO $$ BEGIN IF NOT EXISTS(SELECT 1 FROM pg_trigger WHERE tgrelid='comercial.cfop_param_formulacao'::regclass AND tgname='validar_vigencia') THEN
CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_formulacao FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia(); END IF; END $$;

DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='portal_bi_writer') THEN
GRANT SELECT,INSERT,UPDATE ON comercial.cfop_param_formulacao TO portal_bi_writer; END IF; END $$;

CREATE TABLE IF NOT EXISTS comercial.cfop_param_mix_cenario (
id uuid PRIMARY KEY,chave text NOT NULL,versao integer NOT NULL CHECK(versao>0),
vigencia_inicio date NOT NULL,vigencia_fim date,criado_por bigint NOT NULL,
criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),motivo text NOT NULL,
codigo text NOT NULL,aves numeric(28,10) NOT NULL CHECK (aves>=0),peso_medio numeric(38,20) NOT NULL CHECK (peso_medio>=0),origem text NOT NULL,UNIQUE(chave,versao),CHECK(vigencia_fim IS NULL OR vigencia_fim>vigencia_inicio));

CREATE INDEX IF NOT EXISTS cfop_param_mix_cenario_chave_inicio ON comercial.cfop_param_mix_cenario(chave,vigencia_inicio);

DO $$ BEGIN IF NOT EXISTS(SELECT 1 FROM pg_trigger WHERE tgrelid='comercial.cfop_param_mix_cenario'::regclass AND tgname='validar_vigencia') THEN
CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_mix_cenario FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia(); END IF; END $$;

DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='portal_bi_writer') THEN
GRANT SELECT,INSERT,UPDATE ON comercial.cfop_param_mix_cenario TO portal_bi_writer; END IF; END $$;

COMMIT;
