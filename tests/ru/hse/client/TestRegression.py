from unittest.mock import MagicMock, Mock, patch

import pytest
import requests

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.AccountManager import AccountManager
from ru.hse.client.ApiClient import ApiClient
from ru.hse.client.Client import Client


@pytest.mark.parametrize("body", [None, "text|with|pipes", 0, 42, -7, 0.0, 125.5])
def test_response_round_trip(body):
    response = OperationResponse(0, body)
    decoded = OperationResponse.from_string(response.to_result_string())
    assert decoded.code == response.code
    assert decoded.body == body
    assert type(decoded.body) is type(body)


def test_nested_response_and_exception_strings():
    response = OperationResponse(4, OperationResponse(5, "details"))
    decoded = OperationResponse.from_string(response.to_result_string())
    assert decoded.code == 4
    assert decoded.body.code == 5
    assert decoded.body.body == "details"
    exception = OperationException(response)
    assert str(exception) == "INCORRECT RESPONCE[UNDEFINED ERROR[details]]"
    assert exception.to_result_string() == response.to_result_string()


@pytest.mark.parametrize("payload", ["", "-1", "0|2|invalid", "0|9|x", "0|1"])
def test_malformed_response_retains_original_text(payload):
    result = OperationResponse.from_string(payload)
    assert result.code == OperationResponse.UNDEFINED_ERROR
    assert result.body == payload


@pytest.mark.parametrize(
    "response",
    [
        OperationResponse.ACCOUNT_MANAGER_RESPONSE,
        OperationResponse.NO_USER_INCORRECT_PASSWORD_RESPONSE,
        OperationResponse.UNDEFINED_ERROR_RESPONSE,
        OperationResponse.NOT_LOGGED_RESPONSE,
        OperationResponse.INCORRECT_SESSION_RESPONSE,
        OperationResponse.SUCCEED_RESPONSE,
        OperationResponse.NO_MONEY_RESPONSE,
        OperationResponse.ENCODING_ERROR_RESPONSE,
        OperationResponse.ALREADY_INITIATED_RESPONSE,
        OperationResponse.NULL_ARGUMENT_EXCEPTION,
        OperationResponse.CONNECTION_ERROR_RESPONSE,
    ],
)
def test_public_response_constants(response):
    assert (
        OperationResponse.from_string(response.to_result_string()).code == response.code
    )
    assert response.body is None


@pytest.mark.parametrize(
    "method, arguments, path, payload",
    [
        (
            "register",
            ("user", "secret"),
            "/register",
            {"login": "user", "password": "secret"},
        ),
        (
            "login",
            ("user", "secret"),
            "/login",
            {"login": "user", "password": "secret"},
        ),
        ("logout", ("user", 1), "/account/logout", {"login": "user", "session": 1}),
        (
            "get_balance",
            ("user", 1),
            "/account/balance",
            {"login": "user", "session": 1},
        ),
        (
            "deposit",
            ("user", 1, 5.0),
            "/account/deposit",
            {"login": "user", "session": 1, "amount": 5.0},
        ),
        (
            "withdraw",
            ("user", 1, 5.0),
            "/account/withdraw",
            {"login": "user", "session": 1, "amount": 5.0},
        ),
    ],
)
def test_api_routes_timeout_and_default_tls_verification(
    method, arguments, path, payload
):
    with patch("ru.hse.client.ApiClient.requests.post") as post:
        post.return_value.text = "0"
        client = ApiClient("https://example.test/", timeout=2.0)
        response = getattr(client, method)(*arguments)
        assert response.code == OperationResponse.SUCCEED
        post.assert_called_once_with(
            f"https://example.test{path}",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=2.0,
        )


@pytest.mark.parametrize(
    "error, code",
    [
        (requests.ConnectionError("offline"), OperationResponse.CONNECTION_ERROR),
        (requests.Timeout("timeout"), OperationResponse.CONNECTION_ERROR),
        (requests.HTTPError("500"), OperationResponse.UNDEFINED_ERROR),
    ],
)
def test_api_transport_errors(error, code):
    with patch("ru.hse.client.ApiClient.requests.post", side_effect=error):
        response = ApiClient("https://example.test").get_balance("user", 1)
        assert response.code == code


def test_ping_retries_tcp_connection():
    connection = MagicMock()
    with patch(
        "ru.hse.client.ApiClient.socket.create_connection",
        side_effect=[OSError("offline"), connection],
    ) as connect:
        assert ApiClient("http://localhost:7000").ping("localhost", 2)
        assert connect.call_count == 2
        connect.assert_called_with(("localhost", 7000), timeout=5.0)


def test_ping_no_attempts_and_invalid_host():
    with patch("ru.hse.client.ApiClient.socket.create_connection") as connect:
        client = ApiClient("https://example.test")
        assert not client.ping("example.test", 0)
        assert not client.ping("http://[invalid", 2)
        connect.assert_not_called()


def test_invalid_deposit_session_and_invalid_balance_body():
    storage = Mock(spec=IAccountDataSource)
    account = Account("user")
    account.init_data_storage(storage)
    account.active_session = 1
    storage.deposit.return_value = OperationResponse.INCORRECT_SESSION_RESPONSE
    assert account.deposit(1.0).code == OperationResponse.INCORRECT_SESSION
    storage.get_balance.return_value = OperationResponse(0, "invalid balance")
    assert account.get_balance().code == OperationResponse.INCORRECT_RESPONSE


def test_register_session_zero_duplicate_and_logout():
    auth = Mock(spec=IAuthorizationSource)
    data = Mock(spec=IAccountDataSource)
    auth.register.return_value = OperationResponse(0, 0)
    auth.logout.return_value = OperationResponse.SUCCEED_RESPONSE
    client = Client(auth, data)
    account = client.register("user", "secret")
    assert account is not None
    assert account.active_session == 0
    auth.register.assert_called_once_with("user", "encoded_secret")
    assert client.get_account_manager().active_accounts["user"] is account
    with pytest.raises(OperationException) as error:
        client.register("user", "secret")
    assert error.value.response.code == OperationResponse.ALREADY_INITIATED
    assert client.logout(account)
    assert account.active_session is None


@pytest.mark.parametrize("body", [None, "session", True, 1.0])
def test_invalid_session_body_is_reported(body):
    auth = Mock(spec=IAuthorizationSource)
    auth.login.return_value = OperationResponse(0, body)
    manager = AccountManager(auth, Mock(spec=IAccountDataSource))
    assert manager.login("user", "secret") is None
    assert (
        manager.get_exceptions()[-1].response.code
        == OperationResponse.INCORRECT_RESPONSE
    )


def test_manager_rejects_reinitialization():
    auth = Mock(spec=IAuthorizationSource)
    data = Mock(spec=IAccountDataSource)
    manager = AccountManager(auth, data)
    with pytest.raises(OperationException) as error:
        manager.init(auth, data)
    assert error.value.response.code == OperationResponse.ALREADY_INITIATED
