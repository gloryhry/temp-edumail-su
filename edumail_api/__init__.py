"""edumail.su 临时邮箱 API 调用库。"""

from .client import EdumailClient
from .exceptions import (
    ComponentNotFoundError,
    EdumailApiError,
    EdumailProtocolError,
    EdumailTransportError,
)
from .models import (
    EmailOperationResult,
    HttpResponse,
    LivewireComponentSnapshot,
    LivewireResponse,
    MailMessage,
    MailboxPage,
    MailboxState,
    Timestamp,
)
from .transport import BaseTransport, UrllibTransport

__all__ = [
    "ComponentNotFoundError",
    "EdumailApiError",
    "EdumailClient",
    "EdumailProtocolError",
    "EdumailTransportError",
    "BaseTransport",
    "EmailOperationResult",
    "HttpResponse",
    "LivewireComponentSnapshot",
    "LivewireResponse",
    "MailMessage",
    "MailboxPage",
    "MailboxState",
    "Timestamp",
    "UrllibTransport",
]
