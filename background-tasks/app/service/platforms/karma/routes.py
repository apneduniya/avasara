from enum import Enum


class KarmaAPIRoutes(Enum):
    """
    Enum for KarmaHQ API routes
    """

    BASE = "https://gapapi.karmahq.xyz/v2"

    REGISTRY = "/registry"
