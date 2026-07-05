import logging
from typing import Callable, cast

import uvicorn.protocols.websockets.websockets_impl

dont_log_list: set[Callable] = set()


def dont_log(func: Callable):
    dont_log_list.add(func)
    return func


def span_of_function(func: Callable):
    start, end = func.__code__.co_firstlineno, func.__code__.co_firstlineno
    for _, _, line in func.__code__.co_lines():
        if line is None:
            continue
        start = min(start, line)
        end = max(end, line)
    return start, end


def register_HttpFilter():
    class HttpFilter(logging.Filter):
        def filter(self, record: logging.LogRecord) -> bool:
            import inspect

            frame = inspect.currentframe()
            while True:
                if frame is None:
                    return True
                if frame.f_locals.get("scope") is not None:
                    scope = frame.f_locals["scope"]
                    break
                frame = frame.f_back
            try:
                func: Callable = scope["endpoint"]
            except KeyError:  # 404
                return True
            return func not in dont_log_list

    logging.getLogger("uvicorn.access").addFilter(HttpFilter())


def register_ws_filter():
    class WSlogRecord(logging.LogRecord):
        def __init__(self) -> None:
            self.websocket: (
                uvicorn.protocols.websockets.websockets_impl.WebSocketProtocol
            )
            raise TypeError

    class WSFilter(logging.Filter):
        def filter(self, record: logging.LogRecord) -> bool:
            if not hasattr(record, "websocket"):
                return True

            websocket = cast(
                WSlogRecord,
                record,
            ).websocket.scope
            try:
                endpoint: Callable = cast(dict, websocket)["endpoint"]
            except KeyError:
                # print(record)
                return True
            return endpoint not in dont_log_list

    logging.getLogger("uvicorn.error").addFilter(WSFilter())
    # logging.getLogger("uvicorn.protocols.websockets").addFilter(WSFilter())


def register_log_filter():
    register_HttpFilter()
    register_ws_filter()


register_log_filter()
