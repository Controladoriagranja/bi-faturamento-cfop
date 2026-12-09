"""Router independente, usando sessão CENTRAL encaminhada pelo Worker."""
from datetime import date
from uuid import UUID
from typing import Any
import psycopg
from fastapi import APIRouter, HTTPException, Request, Query
from pydantic import BaseModel, ConfigDict, Field
from comercial_acesso import identity
from .catalog import CATALOG
from .service import spec_for, list_rows, history, save, writer

READ = 'comercial.parametros.consultar'
EDIT = 'comercial.parametros.editar'


class ParameterInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    # Aceito para compatibilidade com a primeira tela; não filtra nem agenda.
    vigencia_inicio: date | None = None
    motivo: str = Field(min_length=5, max_length=1000)
    versao_esperada: int | None = Field(default=None, strict=True, ge=1)
    dados: dict[str, Any]


def authorize(request, edit=False):
    user = identity(request)
    permissions = user.get('operationPermissions')
    if not isinstance(permissions, list) or any(not isinstance(p, str) for p in permissions):
        raise HTTPException(503, 'Resposta de permissões da CENTRAL inválida.')
    can_edit = EDIT in permissions
    if edit and user.get('sessionPreview'):
        raise HTTPException(403, 'Visualização como usuário permite somente consultas.')
    if not (can_edit or (not edit and READ in permissions)):
        raise HTTPException(403, 'Permissão ' + (EDIT if edit else READ) + ' necessária.')
    actor = user.get('id')
    if type(actor) is not int or actor <= 0:
        raise HTTPException(503, 'Identificador da CENTRAL inválido.')
    return actor, can_edit


def database_error():
    return HTTPException(503, 'Cadastro indisponível. Conferir migração e permissões da conexão PostgreSQL na API.')


def criar_router_parametros_cfop(banco):
    router = APIRouter(prefix='/api/comercial/parametros-cfop', tags=['Parâmetros CFOP'])

    @router.get('/catalogo')
    def catalogo(request: Request):
        _, can_edit = authorize(request)
        return dict(cadastros=CATALOG, pode_editar=can_edit, modo='registro_atual_com_auditoria', integrado_calculo=False)

    @router.get('/{slug}')
    def listar(slug: str, request: Request, data: date | None = None,
               busca: str = Query('', max_length=200), pagina: int = Query(1, ge=1, le=100000),
               tamanho: int = Query(30, ge=1, le=100)):
        authorize(request)
        spec_for(slug)
        try:
            with banco() as conn:
                return list_rows(conn, slug, None, busca, pagina, tamanho)
        except psycopg.Error:
            raise database_error() from None

    @router.get('/{slug}/{record_id}/historico')
    def historico(slug: str, record_id: UUID, request: Request):
        authorize(request)
        spec_for(slug)
        try:
            with banco() as conn:
                return history(conn, slug, record_id)
        except psycopg.Error:
            raise database_error() from None

    def persist(slug, body, request, record_id=None):
        actor, _ = authorize(request, edit=True)
        spec_for(slug)
        if not body.motivo.strip() or len(body.motivo.strip()) < 5:
            raise HTTPException(422, 'Informe um motivo com pelo menos cinco caracteres.')
        if record_id and body.versao_esperada is None:
            raise HTTPException(422, 'Informe a versão esperada para editar.')
        try:
            with writer() as conn:
                return dict(registro=save(conn, slug, body, actor, record_id))
        except psycopg.errors.UniqueViolation:
            raise HTTPException(409, 'Cadastro concorrente. Atualize a consulta.') from None
        except psycopg.Error:
            raise database_error() from None

    @router.post('/{slug}', status_code=201)
    def criar(slug: str, body: ParameterInput, request: Request):
        return persist(slug, body, request)

    @router.put('/{slug}/{record_id}')
    def editar(slug: str, record_id: UUID, body: ParameterInput, request: Request):
        return persist(slug, body, request, record_id)

    return router
