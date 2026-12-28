import argparse
from collections.abc import Sequence
from importlib.metadata import PackageNotFoundError, version


def package_version() -> str:
    try:
        return version("wid")
    except PackageNotFoundError:
        return "unknown"


PORT_MAX = 65535


def port_number(text: str) -> int:
    refusal = argparse.ArgumentTypeError(f"{text!r} is not a port (use 0 to {PORT_MAX})")
    try:
        port = int(text)
    except ValueError:
        raise refusal from None
    if not 0 <= port <= PORT_MAX:
        raise refusal
    return port


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wid", description="A dice roller for We're in Danger, in the terminal or a browser."
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {package_version()}")
    parser.add_argument("session", nargs="?", help="a saved game to open (a .json file)")
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="check that this installation works, without a terminal, then exit",
    )
    parser.add_argument(
        "--gm",
        action="store_true",
        help="run the Game Master's screen: Dangers and the scene instead of a character",
    )
    parser.add_argument(
        "--web",
        default=True,
        action=argparse.BooleanOptionalAction,
        help="play in the browser (the default); --no-web plays in the terminal",
    )
    parser.add_argument(
        "--port", type=port_number, help="in the browser: the port (default 8765, or any free one)"
    )
    parser.add_argument(
        "--no-browser", action="store_true", help="in the browser: only print the address to open"
    )
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    arg_parser = _build_parser()
    arguments = arg_parser.parse_args(argv)
    if (arguments.port is not None or arguments.no_browser) and not arguments.web:
        arg_parser.error("--port and --no-browser are for the browser, so leave out --no-web")
    if arguments.self_test:
        from wid.selftest import run_self_test

        raise SystemExit(run_self_test())
    from wid.sessions import Role, file_role

    # A save opens in the role it was saved in; --gm on a player's file is refused on screen.
    gm = arguments.gm or (arguments.session is not None and file_role(arguments.session) == Role.GM)
    if arguments.web:
        from wid.web.server import serve

        raise SystemExit(
            serve(
                port=arguments.port,
                open_browser=not arguments.no_browser,
                open_path=arguments.session,
                gm=gm,
            )
        )
    # Imported here so the browser and --self-test do not load the terminal interface first.
    from wid.ui.switch import run_roles

    run_roles(Role.GM if gm else Role.PLAYER, arguments.session)
