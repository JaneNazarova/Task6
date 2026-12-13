"""References consumed dynamically by javaobj, unittest.mock and pytest.

This file is input to Vulture only; it is never imported or executed.
See reports/analysis.md for an explanation of each group.
"""

from unittest.mock import Mock

from javaobj.v1.beans import JavaClass, JavaObject

from tests.ru.hse.client.TestServerClientSystem import TestServerClientSystem

_java_class = JavaClass()
_java_class.serialVersionUID
_java_class.flags
_java_class.fields_names
_java_class.fields_types
_java_class.superclass
JavaObject().classdesc

_mock = Mock()
_mock.return_value
_mock.side_effect

TestServerClientSystem.server_for_tests
