"""
Result Type - BiblioAnalyzer

Implementacion del patron Result para manejo explicito de errores
sin excepciones. Inspirado en Rust Result<T, E>.

El tipo Result permite representar el resultado de una operacion
que puede fallar, sin usar excepciones para el flujo normal de control.
"""
from typing import TypeVar, Generic, Callable, Optional, Any
from dataclasses import dataclass
from abc import ABC, abstractmethod

# Tipos genericos
T = TypeVar("T")  # Tipo de exito
E = TypeVar("E")  # Tipo de error
U = TypeVar("U")  # Tipo transformado


class Result(ABC, Generic[T]):
    """
    Clase abstracta que representa el resultado de una operacion.

    Un Result puede ser:
    - Success[T]: Operacion exitosa con un valor
    - Failure[E]: Operacion fallida con un error

    Este patron permite un manejo explicito de errores sin
    necesidad de excepciones para el flujo normal.
    """

    @abstractmethod
    def is_success(self) -> bool:
        """Retorna True si el resultado es exitoso."""
        pass

    @abstractmethod
    def is_failure(self) -> bool:
        """Retorna True si el resultado es un error."""
        pass

    @abstractmethod
    def get_value(self) -> T:
        """Obtiene el valor si es exitoso, lanza excepcion si es error."""
        pass

    @abstractmethod
    def get_error(self) -> Any:
        """Obtiene el error si fallo, lanza excepcion si es exitoso."""
        pass

    @abstractmethod
    def get_value_or(self, default: T) -> T:
        """Obtiene el valor o el default si es error."""
        pass

    @abstractmethod
    def map(self, fn: Callable[[T], U]) -> "Result[U]":
        """Transforma el valor si es exitoso."""
        pass

    @abstractmethod
    def map_error(self, fn: Callable[[Any], Any]) -> "Result[T]":
        """Transforma el error si fallo."""
        pass

    @abstractmethod
    def flat_map(self, fn: Callable[[T], "Result[U]"]) -> "Result[U]":
        """Aplica una funcion que retorna otro Result (monad bind)."""
        pass

    @abstractmethod
    def on_success(self, fn: Callable[[T], None]) -> "Result[T]":
        """Ejecuta una funcion si es exitoso."""
        pass

    @abstractmethod
    def on_failure(self, fn: Callable[[Any], None]) -> "Result[T]":
        """Ejecuta una funcion si es error."""
        pass


@dataclass
class Success(Result[T]):
    """
    Representa un resultado exitoso con un valor.
    """

    _value: T

    def is_success(self) -> bool:
        return True

    def is_failure(self) -> bool:
        return False

    def get_value(self) -> T:
        return self._value

    def get_error(self) -> Any:
        raise RuntimeError("Cannot get error from Success")

    def get_value_or(self, default: T) -> T:
        return self._value

    def map(self, fn: Callable[[T], U]) -> "Result[U]":
        try:
            return Success(fn(self._value))
        except Exception as e:
            return Failure(e)

    def map_error(self, fn: Callable[[Any], Any]) -> "Result[T]":
        return self

    def flat_map(self, fn: Callable[[T], "Result[U]"]) -> "Result[U]":
        try:
            return fn(self._value)
        except Exception as e:
            return Failure(e)

    def on_success(self, fn: Callable[[T], None]) -> "Result[T]":
        fn(self._value)
        return self

    def on_failure(self, fn: Callable[[Any], None]) -> "Result[T]":
        return self


@dataclass
class Failure(Result[T]):
    """
    Representa un resultado fallido con un error.
    """

    _error: Any

    def is_success(self) -> bool:
        return False

    def is_failure(self) -> bool:
        return True

    def get_value(self) -> T:
        if isinstance(self._error, Exception):
            raise self._error
        raise RuntimeError(str(self._error))

    def get_error(self) -> Any:
        return self._error

    def get_value_or(self, default: T) -> T:
        return default

    def map(self, fn: Callable[[T], U]) -> "Result[U]":
        return Failure(self._error)

    def map_error(self, fn: Callable[[Any], Any]) -> "Result[T]":
        return Failure(fn(self._error))

    def flat_map(self, fn: Callable[[T], "Result[U]"]) -> "Result[U]":
        return Failure(self._error)

    def on_success(self, fn: Callable[[T], None]) -> "Result[T]":
        return self

    def on_failure(self, fn: Callable[[Any], None]) -> "Result[T]":
        fn(self._error)
        return self


# Funciones de conveniencia
def ok(value: T) -> Result[T]:
    """Crea un resultado exitoso."""
    return Success(value)


def fail(error: Any) -> Result[T]:
    """Crea un resultado fallido."""
    return Failure(error)