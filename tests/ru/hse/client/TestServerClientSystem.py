import os
import shutil
import time
from pathlib import Path
from subprocess import PIPE, STDOUT, Popen, TimeoutExpired
from uuid import uuid4

import pytest
import requests

from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.Client import Client


def _wait_server(process: Popen, timeout_s: float = 30.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError("Java server exited; see reports/server.log")
        try:
            response = requests.post(
                "http://127.0.0.1:7000/account/balance",
                json={"login": "__readiness__", "session": 0},
                timeout=0.5,
            )
            if response.status_code == 200:
                return
        except requests.RequestException:
            time.sleep(0.1)
    raise RuntimeError(f"Java API did not become ready within {timeout_s}s")


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self):
        if os.getenv("SERVER_URL"):
            yield "external-server"
            return

        project_root = Path(__file__).resolve().parents[4]
        java_home = os.getenv("JAVA_HOME")
        java = (
            str(Path(java_home) / "bin" / "java") if java_home else shutil.which("java")
        )
        if java is None:
            raise RuntimeError("Install Java 21 or set JAVA_HOME")
        reports = project_root / "reports"
        reports.mkdir(exist_ok=True)
        with (reports / "server.log").open("w", encoding="utf-8") as output:
            process = Popen(
                [java, "-jar", "HomeTask04Java.jar"],
                cwd=project_root / "server",
                stdin=PIPE,
                stdout=output,
                stderr=STDOUT,
                text=True,
            )
            try:
                _wait_server(process)
                yield "local-server"
            finally:
                try:
                    process.communicate("stop\n", timeout=5)
                except TimeoutExpired, OSError:
                    process.kill()
                    process.communicate(timeout=5)

    def setup_method(self):
        self.client = Client(os.getenv("SERVER_URL", "http://localhost:7000"))

    def test_client_register_success(self):
        account = self.client.register(f"register_{uuid4().hex}", "somePassword")
        assert account is not None
        assert account.active_session
        assert self.client.logout(account)

    def test_client_login_success(self):
        login = f"relogin_{uuid4().hex}"
        account = self.client.register(login, "somePassword")
        assert self.client.logout(account)
        account = self.client.login(login, "somePassword")
        assert account is not None
        assert account.active_session
        assert self.client.logout(account)

    def test_balance_operations_and_insufficient_funds(self):
        account = self.client.register(f"balance_{uuid4().hex}", "somePassword")
        assert account is not None
        assert self.client.get_balance(account) == 0.0
        assert self.client.deposit(account, 125.5) == 125.5
        assert self.client.withdraw(account, 25.5) == 100.0
        with pytest.raises(OperationException) as error:
            self.client.withdraw(account, 101.0)
        assert error.value.response.code == OperationResponse.NO_MONEY
        assert error.value.response.body == 100.0
        assert self.client.get_balance(account) == 100.0
        assert self.client.logout(account)
