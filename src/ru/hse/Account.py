from collections.abc import Callable

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse


class Account:
    def __init__(self, login: str) -> None:
        self.storage: IAccountDataSource | None = None
        self.login = login
        self.active_session: int | None = None

    def get_login(self) -> str:
        return self.login

    def get_active_session(self) -> int | None:
        return self.active_session

    def withdraw(self, amount: float) -> OperationResponse:
        return self._perform(
            lambda storage, session: storage.withdraw(self.login, session, amount),
            (OperationResponse.SUCCEED, OperationResponse.NO_MONEY),
        )

    def deposit(self, amount: float) -> OperationResponse:
        return self._perform(
            lambda storage, session: storage.deposit(self.login, session, amount),
            (OperationResponse.SUCCEED,),
        )

    def get_balance(self) -> OperationResponse:
        return self._perform(
            lambda storage, session: storage.get_balance(self.login, session),
            (OperationResponse.SUCCEED,),
        )

    def _perform(
        self,
        request: Callable[[IAccountDataSource, int], OperationResponse],
        balance_codes: tuple[int, ...],
    ) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE
        response = request(self.storage, self.active_session)
        return self._validate_response(response, balance_codes)

    @staticmethod
    def _validate_response(
        response: OperationResponse, balance_codes: tuple[int, ...]
    ) -> OperationResponse:
        errors = {
            OperationResponse.CONNECTION_ERROR: (
                OperationResponse.CONNECTION_ERROR_RESPONSE
            ),
            OperationResponse.NOT_LOGGED: OperationResponse.NOT_LOGGED_RESPONSE,
            OperationResponse.INCORRECT_SESSION: (
                OperationResponse.INCORRECT_SESSION_RESPONSE
            ),
        }
        if response.code in errors:
            return errors[response.code]
        if response.code == OperationResponse.UNDEFINED_ERROR:
            return response
        if response.code in balance_codes and isinstance(response.body, float):
            return OperationResponse(response.code, response.body)
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def init_data_storage(self, accounts_data: IAccountDataSource | None) -> None:
        self.storage = accounts_data
