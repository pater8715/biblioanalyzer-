"""
Domain Errors - BiblioAnalyzer

Excepciones especificas del dominio. Estas excepciones representan
errores de negocio que son parte del flujo normal de la aplicacion.

Regla hexagonal: Estas excepciones pertenecen al dominio y pueden
ser lanzadas desde cualquier capa, pero deben ser manejadas
en la capa de aplicacion o infrastructure.
"""


class BiblioAnalyzerError(Exception):
    """
    Excepcion base para todos los errores de BiblioAnalyzer.

    Todas las excepciones del dominio heredan de esta clase,
    permitiendo un manejo consistente de errores.
    """

    def __init__(self, message: str, code: str = None):
        super().__init__(message)
        self.message = message
        self.code = code or "UNKNOWN_ERROR"

    def to_dict(self) -> dict:
        """Convierte el error a diccionario para API responses."""
        return {
            "error": self.code,
            "message": self.message,
        }


class RepositoryError(BiblioAnalyzerError):
    """
    Error de persistencia o acceso a datos.

    Se lanza cuando ocurre un error en el repositorio,
    como problemas de conexion a la base de datos,
    errores de serializacion, etc.
    """

    def __init__(self, message: str, original_error: Exception = None):
        super().__init__(message, code="REPOSITORY_ERROR")
        self.original_error = original_error

    def to_dict(self) -> dict:
        result = super().to_dict()
        if self.original_error:
            result["details"] = str(self.original_error)
        return result


class NotFoundError(BiblioAnalyzerError):
    """
    Error cuando un recurso no se encuentra.

    Se lanza cuando se intenta acceder a una entidad que
    no existe en el repositorio.
    """

    def __init__(self, entity_type: str, identifier: str):
        message = f"{entity_type} con ID '{identifier}' no encontrado"
        super().__init__(message, code="NOT_FOUND")
        self.entity_type = entity_type
        self.identifier = identifier

    def to_dict(self) -> dict:
        return {
            "error": self.code,
            "message": self.message,
            "entity_type": self.entity_type,
            "identifier": self.identifier,
        }


class ValidationError(BiblioAnalyzerError):
    """
    Error de validacion de datos.

    Se lanza cuando los datos de entrada no cumplen
    con las reglas de validacion del dominio.
    """

    def __init__(self, message: str, field: str = None, value: any = None):
        super().__init__(message, code="VALIDATION_ERROR")
        self.field = field
        self.value = value

    def to_dict(self) -> dict:
        result = super().to_dict()
        if self.field:
            result["field"] = self.field
        if self.value is not None:
            result["value"] = str(self.value)
        return result


class ImportError(BiblioAnalyzerError):
    """
    Error durante la importacion de documentos.

    Se lanza cuando ocurre un error al importar
    documentos desde archivos externos (CSV, RIS, BibTeX).
    """

    def __init__(
        self,
        message: str,
        filename: str = None,
        line_number: int = None,
        original_error: Exception = None
    ):
        super().__init__(message, code="IMPORT_ERROR")
        self.filename = filename
        self.line_number = line_number
        self.original_error = original_error

    def to_dict(self) -> dict:
        result = super().to_dict()
        if self.filename:
            result["filename"] = self.filename
        if self.line_number:
            result["line_number"] = self.line_number
        if self.original_error:
            result["details"] = str(self.original_error)
        return result


class NetworkAnalysisError(BiblioAnalyzerError):
    """
    Error durante el analisis de redes.

    Se lanza cuando ocurre un error al construir o
    analizar redes de coautoria o co-palabras.
    """

    def __init__(self, message: str, network_type: str = None):
        super().__init__(message, code="NETWORK_ERROR")
        self.network_type = network_type

    def to_dict(self) -> dict:
        result = super().to_dict()
        if self.network_type:
            result["network_type"] = self.network_type
        return result


class PrismaWorkflowError(BiblioAnalyzerError):
    """
    Error en el flujo de trabajo PRISMA.

    Se lanza cuando ocurre un error durante las
    etapas del proceso PRISMA (identification, screening, etc.).
    """

    def __init__(
        self,
        message: str,
        stage: str = None,
        project_id: str = None
    ):
        super().__init__(message, code="PRISMA_ERROR")
        self.stage = stage
        self.project_id = project_id

    def to_dict(self) -> dict:
        result = super().to_dict()
        if self.stage:
            result["stage"] = self.stage
        if self.project_id:
            result["project_id"] = self.project_id
        return result


class ConfigurationError(BiblioAnalyzerError):
    """
    Error de configuracion de la aplicacion.

    Se lanza cuando falta una configuracion necesaria
    o tiene un valor invalido.
    """

    def __init__(self, message: str, config_key: str = None):
        super().__init__(message, code="CONFIG_ERROR")
        self.config_key = config_key

    def to_dict(self) -> dict:
        result = super().to_dict()
        if self.config_key:
            result["config_key"] = self.config_key
        return result