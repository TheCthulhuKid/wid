import socket
from unittest.mock import patch
from urllib.parse import urlsplit

from wid.web import server


def run_serve(**options):
    """Serve with uvicorn and the browser mocked.

    Returns the exit code, the addresses the server was given (read while it "runs", since the
    socket is closed afterwards), and the browser mock.
    """
    addresses = []
    with (
        patch.object(server.uvicorn, "Server") as uvicorn_server,
        patch.object(server.webbrowser, "open") as browser,
    ):
        uvicorn_server.return_value.run.side_effect = lambda sockets: addresses.extend(
            sock.getsockname() for sock in sockets
        )
        code = server.serve(**options)
    return code, addresses, browser


def test_serves_on_the_loopback_address_and_opens_the_browser(capsys):
    code, addresses, browser = run_serve(port=0)

    assert code == 0
    ((host, port),) = addresses
    (url,) = browser.call_args.args
    assert host == "127.0.0.1"
    assert url.startswith(f"http://127.0.0.1:{port}/?token=")
    assert f"wid is running at {url}" in capsys.readouterr().out


def test_the_printed_address_opens_the_role_wid_started_on(capsys):
    _, _, browser = run_serve(port=0, gm=True)

    (url,) = browser.call_args.args
    assert urlsplit(url).path == "/gm"
    assert url in capsys.readouterr().out


def test_a_taken_default_port_falls_back_to_a_free_one(monkeypatch):
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen()
        monkeypatch.setattr(server, "DEFAULT_PORT", taken.getsockname()[1])

        code, addresses, browser = run_serve(open_browser=False)

        ((_, port),) = addresses
        assert code == 0
        assert port != taken.getsockname()[1]
        browser.assert_not_called()
