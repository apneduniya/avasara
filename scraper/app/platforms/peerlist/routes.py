from enum import Enum


class PeerlistAPIRoutes(Enum):
    """Enum for Peerlist API routes"""

    BASE = "https://peerlist.io/api/v1"

    PEERLIST_JOBS = "/jobs"
