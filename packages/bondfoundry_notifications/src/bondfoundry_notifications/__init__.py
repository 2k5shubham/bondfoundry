"""BondFoundry notifications — opt-in Slack/Teams dispatch for governance events."""

from .channels import ChannelConfig, ChannelType, EncryptedChannelStore
from .events import NotificationEvent, NotificationKind
from .router import NotificationRouter
from .slack import build_slack_block_kit
from .teams import build_teams_adaptive_card

__all__ = [
    "ChannelConfig",
    "ChannelType",
    "EncryptedChannelStore",
    "NotificationEvent",
    "NotificationKind",
    "NotificationRouter",
    "build_slack_block_kit",
    "build_teams_adaptive_card",
]
