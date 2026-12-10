-- Aplicado pela carga autorizada; nao repetir na instalacao da API.
BEGIN;
CREATE TABLE comercial.cfop_param_folha_gestor (
 id uuid PRIMARY KEY, chave text NOT NULL, versao integer NOT NULL CHECK (versao>0),
 vigencia_inicio date NOT NULL, vigencia_fim date, criado_por bigint NOT NULL, criado_em timestamptz NOT NULL DEFAULT clock_timestamp(),
 motivo text NOT NULL, codigo text NOT NULL,
 nome text NOT NULL,
 nivel numeric(28,10) NOT NULL CHECK (nivel >= 0) CHECK (nivel = trunc(nivel)),
 salario numeric(28,10) NOT NULL CHECK (salario >= 0),
 premio numeric(28,10) NOT NULL CHECK (premio >= 0),
 comissao numeric(28,10) NOT NULL CHECK (comissao >= 0) CHECK (comissao <= 100),
 adicional_rca numeric(28,10) NOT NULL CHECK (adicional_rca >= 0) CHECK (adicional_rca <= 100),
 base_manual numeric(28,10) CHECK (base_manual >= 0),
 dsr_comissao numeric(28,10) NOT NULL CHECK (dsr_comissao >= 0) CHECK (dsr_comissao = trunc(dsr_comissao)),
 dsr_premio numeric(28,10) NOT NULL CHECK (dsr_premio >= 0) CHECK (dsr_premio = trunc(dsr_premio)),
 base_encargos numeric(28,10) NOT NULL CHECK (base_encargos >= 0) CHECK (base_encargos = trunc(base_encargos)),
 CHECK (vigencia_fim IS NULL OR vigencia_fim > vigencia_inicio), UNIQUE(chave,versao)
);

CREATE INDEX ON comercial.cfop_param_folha_gestor (chave,vigencia_inicio);

CREATE TRIGGER validar_vigencia BEFORE INSERT OR UPDATE ON comercial.cfop_param_folha_gestor FOR EACH ROW EXECUTE FUNCTION comercial.cfop_param_validar_vigencia();
ALTER TABLE comercial.cfop_param_folha_vendedor
 ADD COLUMN IF NOT EXISTS adicional_modo text CHECK(adicional_modo IN ('DIGITADO','UM_DOZE')),
 ADD COLUMN IF NOT EXISTS percentual_origem text CHECK(percentual_origem IN ('FOLHA','COMISSAO_VENDEDOR')),
 ADD COLUMN IF NOT EXISTS dsr_comissao numeric(28,10) CHECK(dsr_comissao IN(0,1)),
 ADD COLUMN IF NOT EXISTS dsr_premio numeric(28,10) CHECK(dsr_premio IN(0,1)),
 ADD COLUMN IF NOT EXISTS base_encargos numeric(28,10) CHECK(base_encargos IN(0,1));
ALTER TABLE comercial.cfop_param_calendario_folha ADD COLUMN IF NOT EXISTS feriados_locais text;
COMMIT;
