from collections import deque
from collections.abc import Callable
from threading import Lock

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse


class AccountManager:
    def __init__(
        self,
        serv: IAuthorizationSource | None,
        server_accounts_data: IAccountDataSource | None,
    ) -> None:
        self.server_auth_data: IAuthorizationSource | None = None
        self.server_accounts_data: IAccountDataSource | None = None
        self.exceptions_list: deque[OperationException] = deque()
        self.accounts_lock = Lock()
        self.exceptions_lock = Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(serv, server_accounts_data)

    @staticmethod
    def get_encoded_password(password: str | None = None) -> str | None:
        # Compatibility encoding expected by the supplied Java server.
        return f"encoded_{password}" if password else None

    def init(
        self,
        auth_source: IAuthorizationSource | None,
        data_source: IAccountDataSource | None,
    ) -> None:
        if self.server_auth_data is not None or self.server_accounts_data is not None:
            raise OperationException(OperationResponse.ALREADY_INITIATED_RESPONSE)
        if auth_source is None or data_source is None:
            raise OperationException(OperationResponse.NULL_ARGUMENT_EXCEPTION)
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    def register(self, login: str | None, password: str | None) -> Account | None:
        return self._authenticate(
            login, password, self.call_register, OperationResponse.ALREADY_INITIATED
        )

    def login(self, login: str | None, password: str | None) -> Account | None:
        return self._authenticate(
            login, password, self.call_login, OperationResponse.ALREADY_LOGGED
        )

    def _authenticate(
        self,
        login: str | None,
        password: str | None,
        request: Callable[[str, str], OperationResponse],
        duplicate_code: int,
    ) -> Account | None:
        hashed = self.get_encoded_password(password)
        if not login or hashed is None:
            self.register_exception(
                OperationException(OperationResponse.NULL_ARGUMENT_EXCEPTION)
            )
            return None
        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
            if active_account is not None:
                session = (
                    active_account.active_session
                    if duplicate_code == OperationResponse.ALREADY_LOGGED
                    else None
                )
                self.register_exception(
                    OperationException(OperationResponse(duplicate_code, session))
                )
                return None
            response = request(login, hashed)
            return self._accept_account(login, response)

    def _accept_account(
        self, login: str, response: OperationResponse
    ) -> Account | None:
        if response.code == OperationResponse.SUCCEED and isinstance(
            response.body, Account
        ):
            self.active_accounts[login] = response.body
            return response.body
        self.register_exception(OperationException(response))
        return None

    def _authorization_source(self) -> IAuthorizationSource:
        if self.server_auth_data is None:
            raise OperationException(OperationResponse.CONNECTION_ERROR_RESPONSE)
        return self.server_auth_data

    def call_register(self, login: str, password: str) -> OperationResponse:
        response = self._authorization_source().register(login, password)
        return self._account_response(
            login,
            response,
            (OperationResponse.ALREADY_INITIATED, OperationResponse.ALREADY_LOGGED),
        )

    def call_login(self, login: str, password: str) -> OperationResponse:
        response = self._authorization_source().login(login, password)
        return self._account_response(
            login,
            response,
            (
                OperationResponse.NO_USER_INCORRECT_PASSWORD,
                OperationResponse.ALREADY_LOGGED,
            ),
        )

    def _account_response(
        self, login: str, response: OperationResponse, allowed_errors: tuple[int, ...]
    ) -> OperationResponse:
        if response.code != OperationResponse.SUCCEED:
            return self._validate_error(response, allowed_errors)
        if type(response.body) is not int:
            return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
        account = Account(login)
        account.active_session = response.body
        account.init_data_storage(self.server_accounts_data)
        return OperationResponse(OperationResponse.SUCCEED, account)

    @staticmethod
    def _validate_error(
        response: OperationResponse, allowed_errors: tuple[int, ...]
    ) -> OperationResponse:
        common_errors = (
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
        )
        if response.code in common_errors + allowed_errors:
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def call_logout(self, account: Account) -> OperationResponse:
        session = account.get_active_session()
        if session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE
        response = self._authorization_source().logout(account.get_login(), session)
        return self._validate_error(
            response,
            (
                OperationResponse.SUCCEED,
                OperationResponse.NOT_LOGGED,
                OperationResponse.INCORRECT_SESSION,
            ),
        )

    def logout(self, account: Account | None) -> bool:
        if account is None or not account.get_login():
            self.register_exception(
                OperationException(OperationResponse.NULL_ARGUMENT_EXCEPTION)
            )
            return False
        with self.accounts_lock:
            return self._logout_active(account.get_login())

    def _logout_active(self, login: str) -> bool:
        active_account = self.active_accounts.get(login)
        if active_account is None:
            self.register_exception(
                OperationException(OperationResponse.NOT_LOGGED_RESPONSE)
            )
            return False
        response = self.call_logout(active_account)
        if response.code == OperationResponse.SUCCEED:
            del self.active_accounts[login]
            active_account.active_session = None
            return True
        self.register_exception(OperationException(response))
        return False

    def register_exception(self, exception: OperationException) -> None:
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return list(self.exceptions_list)
