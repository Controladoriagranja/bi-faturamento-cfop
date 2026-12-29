# CFOP — limite no tratamento

O recebimento do relatório e o tratamento já instalados continuam sendo a origem dos dados. Nenhuma alteração foi executada no PostgreSQL, no importador, no Anderson ou na publicação do Portal.

As telas, APIs locais, cálculos FOB, frete manual e ferramentas posteriores foram retirados da pasta ativa e arquivados em artifacts/arquivado-pos-tratamento-*. Os pacotes antigos em artifacts são históricos, não devem ser reinstalados nesta fase.

tratamento_preservado contém cópias inalteradas dos scripts existentes para referência. Não execute os SQLs automaticamente: são versões históricas, não uma nova migração nem uma exportação atual da produção. regras.py é exclusivo da conferência local, não é o importador de produção.

O ponto de parada desejado é a base tratada antes de qualquer preenchimento manual de frete. Para remover a versão ainda publicada ou desativar módulos no servidor será necessário atuar nessas instalações separadamente.
