"""Erreurs du projet A au format du contrat : {code, message, details}."""
import psycopg.errors as pgerr
from fastapi import APIRouter, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from starlette.exceptions import HTTPException

# Code et message génériques selon le statut HTTP
_GENERIC = {
    401: ("UNAUTHORIZED", "Authentification requise"),
    403: ("FORBIDDEN", "Droits insuffisants"),
    404: ("NOT_FOUND", "Ressource introuvable"),
    422: ("VALIDATION_ERROR", "Données invalides"),
}
# Repli pour un statut sans code générique (400, 409 d'origine inconnue...)
_FALLBACK = ("ERROR", "Erreur")


class ApiError(Exception):
    """Erreur métier : ApiError(409, "VOLUME_EXCEEDED", "...")."""

    def __init__(self, status: int, code: str, message: str, details: dict | None = None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details


def _response(status: int, code: str, message: str, details: dict | None = None,
              headers: dict | None = None) -> JSONResponse:
    body = {"code": code, "message": message, "details": jsonable_encoder(details or {})}
    return JSONResponse(body, status_code=status, headers=headers)


class _ProjetARoute(APIRoute):
    """Route qui convertit elle-même ses erreurs au format du contrat."""

    def get_route_handler(self):
        handler = super().get_route_handler()

        async def custom_handler(request: Request) -> Response:
            try:
                return await handler(request)
            except ApiError as exc:
                return _response(exc.status, exc.code, exc.message, exc.details)
            except HTTPException as exc:
                code, message = _GENERIC.get(exc.status_code, _FALLBACK)
                if isinstance(exc.detail, str):
                    message = exc.detail
                return _response(exc.status_code, code, message, headers=exc.headers)
            except RequestValidationError as exc:
                code, message = _GENERIC[422]
                return _response(422, code, message, {"errors": jsonable_encoder(exc.errors())})
            except pgerr.UniqueViolation:
                return _response(409, "ALREADY_EXISTS", "Cette valeur existe déjà")
            except pgerr.ForeignKeyViolation as exc:
                if "still referenced" in str(exc):
                    return _response(409, "IN_USE", "Élément encore utilisé ailleurs")
                return _response(422, "VALIDATION_ERROR", "Référence inexistante")
            except pgerr.CheckViolation:
                return _response(422, "VALIDATION_ERROR", "Valeurs invalides")

        return custom_handler


def new_router(**kwargs) -> APIRouter:
    """Routeur dont toutes les erreurs sortent au format {code, message, details}."""
    return APIRouter(route_class=_ProjetARoute, **kwargs)
