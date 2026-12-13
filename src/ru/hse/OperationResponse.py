import base64
from io import BytesIO
from typing import ClassVar, cast

from javaobj import dumps, load
from javaobj.v1.beans import JavaClass, JavaObject, JavaString


class OperationResponse:
    SUCCEED = 0
    ALREADY_LOGGED = 1
    NOT_LOGGED = 2
    NO_USER_INCORRECT_PASSWORD = 3
    INCORRECT_RESPONSE = 4
    UNDEFINED_ERROR = 5
    INCORRECT_SESSION = 6
    NO_MONEY = 7
    ENCODING_ERROR = 8
    ALREADY_INITIATED = 9
    NULL_ARGUMENT = 10
    CONNECTION_ERROR = 11

    ACCOUNT_MANAGER_RESPONSE: ClassVar["OperationResponse"]
    NO_USER_INCORRECT_PASSWORD_RESPONSE: ClassVar["OperationResponse"]
    UNDEFINED_ERROR_RESPONSE: ClassVar["OperationResponse"]
    NOT_LOGGED_RESPONSE: ClassVar["OperationResponse"]
    INCORRECT_SESSION_RESPONSE: ClassVar["OperationResponse"]
    SUCCEED_RESPONSE: ClassVar["OperationResponse"]
    NO_MONEY_RESPONSE: ClassVar["OperationResponse"]
    ENCODING_ERROR_RESPONSE: ClassVar["OperationResponse"]
    ALREADY_INITIATED_RESPONSE: ClassVar["OperationResponse"]
    NULL_ARGUMENT_EXCEPTION: ClassVar["OperationResponse"]
    CONNECTION_ERROR_RESPONSE: ClassVar["OperationResponse"]

    def __init__(self, code: int, body: object = None) -> None:
        self.code = code
        self.body = body

    def to_result_string(self) -> str:
        if self.body is None:
            return str(self.code)
        if isinstance(self.body, OperationResponse):
            return f"{self.code}|3|{self.body.to_result_string()}"
        if isinstance(self.body, str):
            return f"{self.code}|1|{self.body}"
        return f"{self.code}|2|{self._response_to_string(self.body)}"

    @classmethod
    def from_string(cls, string: str) -> "OperationResponse":
        try:
            parts = string.split("|", 2)
            code = int(parts[0])
            if code < 0:
                raise ValueError("Negative response code")
            if len(parts) == 1:
                return cls(code)
            if len(parts) != 3:
                raise ValueError("Incomplete response")
            return cls(code, cls._parse_body(int(parts[1]), parts[2]))
        except ValueError, RuntimeError:
            return cls(cls.UNDEFINED_ERROR, string)

    @classmethod
    def _parse_body(cls, mode: int, payload: str) -> object:
        if mode == 1:
            return payload
        if mode == 2:
            return cls._response_from_string(payload)
        if mode == 3:
            return cls.from_string(payload)
        raise ValueError("Unknown response mode")

    @staticmethod
    def code_to_error_message(code: int) -> str:
        messages = {
            0: "SUCCEED",
            1: "ALREADY LOGGED OR REGISTERED",
            2: "NOT LOGGED",
            3: "INCORRECT PASSWORD OR NO SUCH USER",
            4: "INCORRECT RESPONCE",
            5: "UNDEFINED ERROR",
            6: "INCORRECT SESSION NUMBER",
            7: "NOT ENOUGH MONEYS ON BALANCE",
            8: "ENCODING CANNOT BE MADE",
            9: "ACCOUNT WAS ALREADY INITIATED",
            10: "Null argument is prohibited",
            11: "No connection to server",
        }
        return messages.get(code, f"CODE_{code}")

    def __str__(self) -> str:
        message = self.code_to_error_message(self.code)
        if self.body is not None:
            return f"{message}[{self.body}]"
        return message

    @staticmethod
    def _number_class(name: str, uid: int) -> JavaClass:
        descriptor = JavaClass()
        descriptor.name = name
        descriptor.serialVersionUID = uid
        descriptor.flags = 2
        return descriptor

    @classmethod
    def _response_to_string(cls, obj: object) -> str:
        if isinstance(obj, bool) or not isinstance(obj, (int, float)):
            raise TypeError("Only numeric Java response bodies can be serialized")
        if isinstance(obj, int):
            descriptor = cls._number_class("java.lang.Long", 4290774380558885855)
            field_type = "J"
        else:
            descriptor = cls._number_class("java.lang.Double", -9172774392245257468)
            field_type = "D"
        descriptor.fields_names = ["value"]
        descriptor.fields_types = [JavaString(field_type)]
        descriptor.superclass = cls._number_class(
            "java.lang.Number", -8742448824652078965
        )
        wrapper = JavaObject()
        wrapper.classdesc = descriptor
        setattr(wrapper, "value", obj)
        return base64.b64encode(cast(bytes, dumps(wrapper))).decode("ascii")

    @staticmethod
    def _response_from_string(string: str) -> int | float:
        try:
            data = base64.b64decode(string, validate=True)
            java_object = load(BytesIO(data))
            value = getattr(java_object, "value", None)
            if type(value) not in (int, float):
                raise ValueError("Expected a Java numeric response body")
            return cast(int | float, value)
        except Exception as error:
            raise ValueError(f"Deserialization error: {error}") from error


OperationResponse.ACCOUNT_MANAGER_RESPONSE = OperationResponse(
    OperationResponse.ALREADY_LOGGED
)
OperationResponse.NO_USER_INCORRECT_PASSWORD_RESPONSE = OperationResponse(
    OperationResponse.NO_USER_INCORRECT_PASSWORD
)
OperationResponse.UNDEFINED_ERROR_RESPONSE = OperationResponse(
    OperationResponse.UNDEFINED_ERROR
)
OperationResponse.NOT_LOGGED_RESPONSE = OperationResponse(OperationResponse.NOT_LOGGED)
OperationResponse.INCORRECT_SESSION_RESPONSE = OperationResponse(
    OperationResponse.INCORRECT_SESSION
)
OperationResponse.SUCCEED_RESPONSE = OperationResponse(OperationResponse.SUCCEED)
OperationResponse.NO_MONEY_RESPONSE = OperationResponse(OperationResponse.NO_MONEY)
OperationResponse.ENCODING_ERROR_RESPONSE = OperationResponse(
    OperationResponse.ENCODING_ERROR
)
OperationResponse.ALREADY_INITIATED_RESPONSE = OperationResponse(
    OperationResponse.ALREADY_INITIATED
)
OperationResponse.NULL_ARGUMENT_EXCEPTION = OperationResponse(
    OperationResponse.NULL_ARGUMENT
)
OperationResponse.CONNECTION_ERROR_RESPONSE = OperationResponse(
    OperationResponse.CONNECTION_ERROR
)
