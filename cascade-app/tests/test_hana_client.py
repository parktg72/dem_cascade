# tests/test_hana_client.py
import pytest
from unittest.mock import patch, MagicMock
from backend.db.hana_client import HanaClient, HanaConnectionError

def test_connect_stores_connection():
    with patch('backend.db.hana_client.dbapi') as mock_dbapi:
        mock_conn = MagicMock()
        mock_dbapi.connect.return_value = mock_conn
        client = HanaClient(host="h", port=30015, user="u", password="p")
        client.connect()
        assert client.is_connected()

def test_connect_raises_on_failure():
    with patch('backend.db.hana_client.dbapi') as mock_dbapi:
        mock_dbapi.connect.side_effect = Exception("Auth failed")
        client = HanaClient(host="h", port=30015, user="u", password="p")
        with pytest.raises(HanaConnectionError, match="Auth failed"):
            client.connect()

def test_query_returns_dataframe():
    with patch('backend.db.hana_client.dbapi') as mock_dbapi:
        mock_cursor = MagicMock()
        mock_cursor.fetchall.return_value = [(1, "test")]
        mock_cursor.description = [("id",), ("name",)]
        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor
        mock_dbapi.connect.return_value = mock_conn
        client = HanaClient(host="h", port=30015, user="u", password="p")
        client.connect()
        df = client.query("SELECT 1 AS id, 'test' AS name FROM DUMMY")
        assert list(df.columns) == ["id", "name"]
        assert len(df) == 1

def test_disconnect_closes_connection():
    with patch('backend.db.hana_client.dbapi') as mock_dbapi:
        mock_conn = MagicMock()
        mock_dbapi.connect.return_value = mock_conn
        client = HanaClient(host="h", port=30015, user="u", password="p")
        client.connect()
        client.disconnect()
        mock_conn.close.assert_called_once()
        assert not client.is_connected()
