from dataclasses import dataclass


@dataclass(frozen=True)
class ErrorSpec:
    code: str
    status: int
    title: str
    detail: str

    @property
    def type(self) -> str:
        return f"https://tudominio.com/problems/{self.code.lower().replace('_', '-')}"


CATALOG = {
    spec.code: spec
    for spec in (
        ErrorSpec("MALFORMED_JSON", 400, "JSON malformado", "El cuerpo de la petición no es un JSON válido."),
        ErrorSpec("CORS_PREFLIGHT_REJECTED", 400, "Petición CORS rechazada",
                  "El origen, el método o los headers no están permitidos."),
        ErrorSpec("PRODUCT_NOT_FOUND", 404, "Producto no encontrado", "No existe el producto solicitado."),
        ErrorSpec("ROUTE_NOT_FOUND", 404, "Ruta no encontrada", "La ruta solicitada no existe."),
        ErrorSpec("METHOD_NOT_ALLOWED", 405, "Método no permitido", "El método no está permitido en esta ruta."),
        ErrorSpec("PRODUCT_CONFLICT", 409, "Conflicto de unicidad", "Ya existe un producto con esos valores."),
        ErrorSpec("PAYLOAD_TOO_LARGE", 413, "Cuerpo demasiado grande", "El cuerpo supera el máximo permitido."),
        ErrorSpec("UNSUPPORTED_MEDIA_TYPE", 415, "Tipo de contenido no soportado",
                  "Se requiere Content-Type application/json."),
        ErrorSpec("VALIDATION_ERROR", 422, "Error de validación", "La petición no es válida."),
        ErrorSpec("RATE_LIMIT_EXCEEDED", 429, "Demasiadas peticiones",
                  "Se superó el límite de peticiones. Intente más tarde."),
        ErrorSpec("INTERNAL_ERROR", 500, "Error interno", "Ocurrió un error inesperado."),
    )
}
